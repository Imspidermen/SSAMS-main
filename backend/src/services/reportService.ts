import { prisma } from '../db/prisma';
import { finishedAttendanceSession } from '../utils/attendanceSessionFilters';

export interface ReportFilter {
  from?: Date;
  to?: Date;
  subjectId?: string;
  departmentId?: string;
  studentId?: string;
  teacherId?: string;
}

const REPORT_LIMIT = 5000;

export async function buildAttendanceReport(filter: ReportFilter) {
  const sessionFilter = {
    subjectId: filter.subjectId,
    teacherId: filter.teacherId,
    subject: filter.departmentId ? { departmentId: filter.departmentId } : undefined,
  };
  const dateFilter = { gte: filter.from, lte: filter.to };
  const studentFilter = { id: filter.studentId, status: 'ACTIVE' as const };

  const [records, sessions] = await prisma.$transaction([
    prisma.attendanceRecord.findMany({
      where: {
        markedAt: dateFilter,
        studentId: filter.studentId,
        session: sessionFilter,
      },
      include: {
        student: { include: { department: true } },
        session: { include: { subject: true, classroom: true, teacher: true } },
      },
      orderBy: { markedAt: 'desc' },
      take: REPORT_LIMIT,
    }),
    prisma.attendanceSession.findMany({
      where: {
        ...sessionFilter,
        ...finishedAttendanceSession(),
        startTime: dateFilter,
      },
      include: {
        subject: {
          include: {
            enrollments: {
              where: { active: true, student: studentFilter },
              include: { student: { include: { department: true } } },
            },
          },
        },
        classroom: true,
        teacher: true,
        attendanceRecords: {
          where: { studentId: filter.studentId },
          select: { studentId: true },
        },
      },
      orderBy: { startTime: 'desc' },
    }),
  ], { isolationLevel: 'RepeatableRead' });

  const absences = [];
  for (const session of sessions) {
    const marked = new Set(session.attendanceRecords.map(({ studentId }) => studentId));
    for (const { student, enrolledAt } of session.subject.enrollments) {
      if (student.semester !== session.semester || student.section !== session.section ||
          enrolledAt > session.startTime || marked.has(student.id)) continue;
      absences.push({
        markedAt: session.startTime,
        student,
        session,
        status: 'ABSENT' as const,
        faceVerified: false,
        livenessVerified: false,
        blinkVerified: false,
        locationVerified: false,
        faceScore: null,
        distanceFromCenterM: null,
      });
    }
    if (absences.length >= REPORT_LIMIT) break;
  }

  const rows = [...records, ...absences]
    .sort((a, b) => b.markedAt.getTime() - a.markedAt.getTime())
    .slice(0, REPORT_LIMIT);

  return rows.map((r) => ({
    date: r.markedAt.toISOString().slice(0, 10),
    time: r.markedAt.toISOString().slice(11, 19),
    studentCode: r.student.studentCode,
    rollNumber: r.student.rollNumber,
    studentName: r.student.fullName,
    department: r.student.department.name,
    subjectCode: r.session.subject.code,
    subjectName: r.session.subject.name,
    classroom: r.session.classroom.name,
    teacher: r.session.teacher.fullName,
    status: r.status,
    faceVerified: r.faceVerified,
    livenessVerified: r.livenessVerified,
    blinkVerified: r.blinkVerified,
    locationVerified: r.locationVerified,
    faceScore: r.faceScore ?? '',
    distanceFromCenterM: r.distanceFromCenterM ?? '',
  }));
}

export function toCsv(rows: Record<string, unknown>[]): string {
  if (rows.length === 0) return '';
  const headers = Object.keys(rows[0]);
  const escape = (value: unknown) => {
    const str = String(value ?? '');
    if (str.includes(',') || str.includes('"') || str.includes('\n')) {
      return `"${str.replace(/"/g, '""')}"`;
    }
    return str;
  };
  const lines = [headers.join(',')];
  for (const row of rows) {
    lines.push(headers.map((h) => escape(row[h])).join(','));
  }
  return lines.join('\n');
}
