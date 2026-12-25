import nodemailer from 'nodemailer';
import { env } from '../config/env';
import { prisma } from '../db/prisma';
import { logger } from '../utils/logger';
import { getPolicy } from './adminService';
import { getOverallAttendance } from './studentService';

const CHECK_INTERVAL_MS = 5 * 60_000;
const RETRY_INTERVAL_MS = 30 * 60_000;
const BATCH_SIZE = 100;

export async function checkLowAttendanceEmails(
  send: (message: { to: string; subject: string; text: string }) => Promise<unknown>,
) {
  const eligible = {
    status: 'ACTIVE' as const,
    lowAttendanceEmailsEnabled: true,
    user: { isActive: true },
  };
  const thresholds = new Map<string, number>();
  let cursor: string | undefined;

  for (;;) {
    const students = await prisma.student.findMany({
      where: { ...eligible, id: { gt: cursor } },
      orderBy: { id: 'asc' },
      take: BATCH_SIZE,
      include: { user: { select: { email: true } } },
    });
    if (students.length === 0) return;
    cursor = students[students.length - 1].id;

    for (const student of students) {
      try {
        let threshold = thresholds.get(student.departmentId);
        if (threshold === undefined) {
          threshold = (await getPolicy(student.departmentId)).minAttendancePercentage;
          thresholds.set(student.departmentId, threshold);
        }
        const { total, present, percentage } = await getOverallAttendance(student);
        const currentStudent = {
          ...eligible,
          id: student.id,
          user: { ...eligible.user, email: student.user.email },
        };

        if (total === 0 || percentage >= threshold) {
          if (student.lowAttendanceEmailSentAt || student.lowAttendanceEmailRetryAt) {
            await prisma.student.updateMany({
              where: {
                ...currentStudent,
                lowAttendanceEmailSentAt: student.lowAttendanceEmailSentAt,
                lowAttendanceEmailRetryAt: student.lowAttendanceEmailRetryAt,
              },
              data: { lowAttendanceEmailSentAt: null, lowAttendanceEmailRetryAt: null },
            });
          }
          continue;
        }
        if (student.lowAttendanceEmailSentAt) continue;

        // Claim this attempt so overlapping workers do not send the same alert.
        const now = new Date();
        const retryAt = new Date(now.getTime() + RETRY_INTERVAL_MS);
        const claim = await prisma.student.updateMany({
          where: {
            ...currentStudent,
            lowAttendanceEmailSentAt: null,
            OR: [{ lowAttendanceEmailRetryAt: null }, { lowAttendanceEmailRetryAt: { lte: now } }],
          },
          data: { lowAttendanceEmailRetryAt: retryAt },
        });
        if (claim.count === 0) continue;

        await send({
          to: student.user.email,
          subject: 'SSAMS low attendance alert',
          text: `Hello ${student.fullName},\n\nYour attendance is ${percentage}% (${present} of ${total} classes). Your required minimum is ${threshold}%.\n\nSign in to SSAMS to review your attendance history. Please contact your teacher if you believe a record needs correction.\n`,
        });
        await prisma.student.updateMany({
          where: { ...currentStudent, lowAttendanceEmailRetryAt: retryAt },
          data: { lowAttendanceEmailSentAt: new Date(), lowAttendanceEmailRetryAt: null },
        });
      } catch {
        // The claim becomes available again after the retry window. Avoid logging
        // student email addresses or SMTP authentication details.
        logger.warn({ studentId: student.id }, 'Could not process low attendance email');
      }
    }
  }
}

export function startLowAttendanceEmails() {
  const { SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SMTP_FROM } = env;
  if (!SMTP_HOST || !SMTP_FROM || !SMTP_USER || !SMTP_PASSWORD) {
    logger.info('Low attendance emails are disabled until SMTP is configured');
    return () => {};
  }

  const transport = nodemailer.createTransport({
    host: SMTP_HOST,
    port: SMTP_PORT,
    secure: SMTP_PORT === 465,
    requireTLS: SMTP_PORT !== 465,
    auth: { user: SMTP_USER, pass: SMTP_PASSWORD },
    connectionTimeout: 15_000,
    greetingTimeout: 15_000,
    socketTimeout: 30_000,
  });
  let running = false;
  const tick = async () => {
    if (running) return;
    running = true;
    try {
      await checkLowAttendanceEmails(async (message) => {
        const result = await transport.sendMail({
          ...message,
          to: { name: '', address: message.to },
          from: { name: 'SSAMS', address: SMTP_FROM },
        });
        if (result.accepted.length === 0) throw new Error('SMTP server did not accept the alert');
      });
    } catch {
      logger.warn('Low attendance email check failed');
    } finally {
      running = false;
    }
  };

  const timer = setInterval(() => void tick(), CHECK_INTERVAL_MS);
  timer.unref();
  void tick();
  return () => clearInterval(timer);
}
