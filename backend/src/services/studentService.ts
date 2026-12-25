import { prisma } from '../db/prisma';
import { NotFoundError } from '../utils/errors';
import type { AttendanceStatus, Student } from '@prisma/client';
import { classesNeededForTarget, attendancePercentage } from '../utils/attendanceMath';
import { finishedAttendanceSession } from '../utils/attendanceSessionFilters';

export async function getStudentByUserId(userId: string) {
  const student = await prisma.student.findUnique({
    where: { userId },
    include: { department: true, faceProfile: true, user: { select: { email: true } } },
  });
  if (!student) throw new NotFoundError('Student profile not found');
  return student;
}

type AttendanceStudent = Pick<Student, 'id' | 'semester' | 'section'>;

async function getAttendanceRows(student: AttendanceStudent) {
  const enrollments = await prisma.studentSubjectEnrollment.findMany({
    where: { studentId: student.id, active: true },
    include: { subject: true },
  });

  const sessions = await prisma.attendanceSession.findMany({
    where: {
      OR: [
        { attendanceRecords: { some: { studentId: student.id } } },
        {
          semester: student.semester,
          section: student.section,
          AND: [
            finishedAttendanceSession(),
            {
              OR: enrollments.map(({ subjectId, enrolledAt }) => ({
                subjectId,
                startTime: { gte: enrolledAt },
              })),
            },
          ],
        },
      ],
    },
    include: {
      subject: true,
      classroom: true,
      teacher: true,
      attendanceRecords: { where: { studentId: student.id } },
    },
  });

  // An eligible class without a saved mark counts as absent once it ends.
  const rows = sessions.map(({ attendanceRecords: [record], ...session }) => ({
    ...(record ?? {
      id: `absent-${session.id}`,
      sessionId: session.id,
      studentId: student.id,
      status: 'ABSENT' as const,
      markedAt: session.startTime,
      faceVerified: false,
      faceScore: null,
      livenessVerified: false,
      blinkVerified: false,
      locationVerified: false,
      locationAccuracyM: null,
      distanceFromCenterM: null,
      verificationMetadata: null,
      createdAt: session.endTime,
      updatedAt: session.endTime,
    }),
    session,
  }));
  rows.sort((a, b) => b.markedAt.getTime() - a.markedAt.getTime());
  return { enrollments, rows };
}

function summarize(rows: { status: AttendanceStatus }[]) {
  const total = rows.length;
  const present = rows.filter(({ status }) => status === 'PRESENT' || status === 'LATE').length;
  return { total, present, absent: total - present, percentage: attendancePercentage(present, total) };
}

export async function getAttendanceOverview(student: Student, minPercentage: number) {
  const { enrollments, rows } = await getAttendanceRows(student);
  const subjectWise = enrollments.map(({ subject }) => {
    const summary = summarize(rows.filter(({ session }) => session.subjectId === subject.id));
    return {
      subjectId: subject.id,
      subjectName: subject.name,
      subjectCode: subject.code,
      ...summary,
      belowThreshold: summary.total > 0 && summary.percentage < minPercentage,
      classesNeededForTarget: classesNeededForTarget(summary.present, summary.total, minPercentage),
    };
  });
  return { overall: summarize(rows), subjectWise, history: rows.slice(0, 200) };
}

export async function getAttendanceHistory(student: Student, limit = 100) {
  const { rows } = await getAttendanceRows(student);
  return rows.slice(0, limit);
}

export async function getOverallAttendance(student: AttendanceStudent) {
  const { rows } = await getAttendanceRows(student);
  return summarize(rows);
}
