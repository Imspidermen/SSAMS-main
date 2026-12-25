import { prisma } from '../db/prisma';
import type { Prisma } from '@prisma/client';
import { hashPassword } from '../utils/password';
import { ConflictError, NotFoundError } from '../utils/errors';
import crypto from 'crypto';
import { getOverallAttendance } from './studentService';
import { finishedAttendanceSession } from '../utils/attendanceSessionFilters';

function generateDevPassword(): string {
  // Only used when an admin does not supply an explicit initial password.
  return `Temp-${crypto.randomBytes(5).toString('hex')}`;
}

// ---------------------------------------------------------------------------
// Departments / Courses / Subjects / Classrooms
// ---------------------------------------------------------------------------

export async function createDepartment(data: { name: string; code: string }) {
  return prisma.department.create({ data });
}

export async function listDepartments() {
  return prisma.department.findMany({ orderBy: { name: 'asc' } });
}

export function updateDepartment(id: string, data: Partial<Parameters<typeof createDepartment>[0]>) {
  return prisma.department.update({ where: { id }, data });
}

export async function createCourse(data: {
  name: string;
  code: string;
  departmentId: string;
  durationSemesters?: number;
}) {
  return prisma.course.create({ data });
}

export async function listCourses() {
  return prisma.course.findMany({ include: { department: true }, orderBy: { name: 'asc' } });
}

export function updateCourse(id: string, data: Partial<Parameters<typeof createCourse>[0]>) {
  return prisma.course.update({ where: { id }, data, include: { department: true } });
}

export async function createSubject(data: {
  name: string;
  code: string;
  departmentId: string;
  courseId?: string;
  semester: number;
  credits?: number;
}) {
  return prisma.subject.create({ data });
}

export async function listSubjects(filter: { departmentId?: string; semester?: number } = {}) {
  return prisma.subject.findMany({
    where: filter,
    include: { department: true },
    orderBy: [{ semester: 'asc' }, { name: 'asc' }],
  });
}

export function updateSubject(
  id: string,
  data: Partial<Omit<Parameters<typeof createSubject>[0], 'courseId'>> & { courseId?: string | null },
) {
  return prisma.subject.update({ where: { id }, data, include: { department: true, course: true } });
}

export async function createClassroom(data: {
  name: string;
  building?: string;
  floor?: string;
  latitude: number;
  longitude: number;
  radiusMeters?: number;
}) {
  return prisma.classroom.create({ data });
}

export async function listClassrooms() {
  return prisma.classroom.findMany({ orderBy: { name: 'asc' } });
}

export async function updateClassroom(
  id: string,
  data: Partial<{
    name: string;
    building: string;
    floor: string;
    latitude: number;
    longitude: number;
    radiusMeters: number;
  }>,
) {
  return prisma.classroom.update({ where: { id }, data });
}

// ---------------------------------------------------------------------------
// Students
// ---------------------------------------------------------------------------

export interface CreateStudentInput {
  email: string;
  lowAttendanceEmailsEnabled?: boolean;
  password?: string;
  studentCode: string;
  rollNumber: string;
  fullName: string;
  phone?: string;
  departmentId: string;
  semester: number;
  section: string;
  academicYear: string;
}

export async function createStudent(input: CreateStudentInput) {
  const existingUser = await prisma.user.findUnique({
    where: { email: input.email.toLowerCase() },
  });
  if (existingUser) throw new ConflictError('A user with this email already exists', 'EMAIL_TAKEN');

  const existingCode = await prisma.student.findUnique({
    where: { studentCode: input.studentCode },
  });
  if (existingCode) throw new ConflictError('Student ID already in use', 'STUDENT_CODE_TAKEN');

  const tempPassword = input.password ?? generateDevPassword();
  const passwordHash = await hashPassword(tempPassword);

  const student = await prisma.$transaction(async (tx) => {
    const user = await tx.user.create({
      data: {
        email: input.email.toLowerCase(),
        passwordHash,
        role: 'STUDENT',
        mustChangePassword: !input.password,
      },
    });
    const created = await tx.student.create({
      data: {
        userId: user.id,
        studentCode: input.studentCode,
        rollNumber: input.rollNumber,
        fullName: input.fullName,
        phone: input.phone,
        departmentId: input.departmentId,
        semester: input.semester,
        section: input.section,
        academicYear: input.academicYear,
        lowAttendanceEmailsEnabled: input.lowAttendanceEmailsEnabled,
      },
    });
    await tx.faceProfile.create({ data: { studentId: created.id, status: 'NOT_ENROLLED' } });
    return created;
  });

  return { student, temporaryPassword: input.password ? undefined : tempPassword };
}

export async function updateStudent(
  id: string,
  data: Partial<CreateStudentInput> & {
    status?: 'ACTIVE' | 'INACTIVE' | 'GRADUATED' | 'SUSPENDED';
  },
) {
  const { password, email, ...rest } = data;
  const passwordHash = password === undefined ? undefined : await hashPassword(password);
  return prisma.$transaction(async (tx) => {
    const student = await tx.student.findUnique({
      where: { id },
      include: { user: { select: { email: true } } },
    });
    if (!student) throw new NotFoundError('Student not found');

    const nextEmail = email?.toLowerCase() ?? student.user.email;
    const emailChanged = nextEmail !== student.user.email;
    await updateLogin(tx, student.userId, emailChanged ? nextEmail : undefined, passwordHash);

    return tx.student.update({
      where: { id },
      data: {
        ...rest,
        ...(emailChanged || rest.lowAttendanceEmailsEnabled === false
          ? { lowAttendanceEmailSentAt: null, lowAttendanceEmailRetryAt: null }
          : {}),
      },
    });
  });
}

async function updateLogin(
  tx: Prisma.TransactionClient,
  userId: string,
  email?: string,
  passwordHash?: string,
) {
  if (email === undefined && passwordHash === undefined) return;
  if (email !== undefined) {
    const existing = await tx.user.findUnique({ where: { email }, select: { id: true } });
    if (existing && existing.id !== userId) {
      throw new ConflictError('A user with this email already exists', 'EMAIL_TAKEN');
    }
  }
  await tx.user.update({
    where: { id: userId },
    data: {
      email,
      passwordHash,
      mustChangePassword: passwordHash === undefined ? undefined : false,
      failedLoginCount: 0,
      lockedUntil: null,
    },
  });
  await tx.refreshToken.updateMany({
    where: { userId, revokedAt: null },
    data: { revokedAt: new Date() },
  });
}

export async function deactivateStudent(id: string) {
  const student = await prisma.student.findUniqueOrThrow({ where: { id } });
  await prisma.user.update({ where: { id: student.userId }, data: { isActive: false } });
  return prisma.student.update({ where: { id }, data: { status: 'INACTIVE' } });
}

export async function reactivateStudent(id: string) {
  const student = await prisma.student.findUniqueOrThrow({ where: { id } });
  await prisma.user.update({ where: { id: student.userId }, data: { isActive: true } });
  return prisma.student.update({ where: { id }, data: { status: 'ACTIVE' } });
}

export async function listStudents(params: {
  page: number;
  pageSize: number;
  search?: string;
  departmentId?: string;
  semester?: number;
  section?: string;
}) {
  const where = {
    AND: [
      params.departmentId ? { departmentId: params.departmentId } : {},
      params.semester ? { semester: params.semester } : {},
      params.section ? { section: params.section } : {},
      params.search
        ? {
            OR: [
              { fullName: { contains: params.search, mode: 'insensitive' as const } },
              { studentCode: { contains: params.search, mode: 'insensitive' as const } },
              { rollNumber: { contains: params.search, mode: 'insensitive' as const } },
            ],
          }
        : {},
    ],
  };

  const [items, total] = await Promise.all([
    prisma.student.findMany({
      where,
      include: {
        department: true,
        faceProfile: true,
        user: { select: { email: true, isActive: true } },
      },
      orderBy: { fullName: 'asc' },
      skip: (params.page - 1) * params.pageSize,
      take: params.pageSize,
    }),
    prisma.student.count({ where }),
  ]);

  return { items, total, page: params.page, pageSize: params.pageSize };
}

// ---------------------------------------------------------------------------
// Teachers
// ---------------------------------------------------------------------------

export interface CreateTeacherInput {
  email: string;
  password?: string;
  employeeCode: string;
  fullName: string;
  phone?: string;
  departmentId: string;
  designation?: string;
}

export async function createTeacher(input: CreateTeacherInput) {
  const existingUser = await prisma.user.findUnique({
    where: { email: input.email.toLowerCase() },
  });
  if (existingUser) throw new ConflictError('A user with this email already exists', 'EMAIL_TAKEN');

  const existingCode = await prisma.teacher.findUnique({
    where: { employeeCode: input.employeeCode },
  });
  if (existingCode) throw new ConflictError('Employee ID already in use', 'EMPLOYEE_CODE_TAKEN');

  const tempPassword = input.password ?? generateDevPassword();
  const passwordHash = await hashPassword(tempPassword);

  const teacher = await prisma.$transaction(async (tx) => {
    const user = await tx.user.create({
      data: {
        email: input.email.toLowerCase(),
        passwordHash,
        role: 'TEACHER',
        mustChangePassword: !input.password,
      },
    });
    return tx.teacher.create({
      data: {
        userId: user.id,
        employeeCode: input.employeeCode,
        fullName: input.fullName,
        phone: input.phone,
        departmentId: input.departmentId,
        designation: input.designation,
      },
    });
  });

  return { teacher, temporaryPassword: input.password ? undefined : tempPassword };
}

export async function listTeachers(params: { page: number; pageSize: number; search?: string }) {
  const where = params.search
    ? {
        OR: [
          { fullName: { contains: params.search, mode: 'insensitive' as const } },
          { employeeCode: { contains: params.search, mode: 'insensitive' as const } },
        ],
      }
    : {};
  const [items, total] = await Promise.all([
    prisma.teacher.findMany({
      where,
      include: { department: true, user: { select: { email: true, isActive: true } } },
      orderBy: { fullName: 'asc' },
      skip: (params.page - 1) * params.pageSize,
      take: params.pageSize,
    }),
    prisma.teacher.count({ where }),
  ]);
  return { items, total, page: params.page, pageSize: params.pageSize };
}

export async function updateTeacher(id: string, input: Partial<CreateTeacherInput>) {
  const { email, password, ...profile } = input;
  const passwordHash = password === undefined ? undefined : await hashPassword(password);
  return prisma.$transaction(async (tx) => {
    const teacher = await tx.teacher.findUniqueOrThrow({
      where: { id },
      include: { user: { select: { email: true } } },
    });
    const nextEmail = email?.toLowerCase();
    await updateLogin(tx, teacher.userId, nextEmail === teacher.user.email ? undefined : nextEmail, passwordHash);
    return tx.teacher.update({
      where: { id },
      data: profile,
      include: { department: true, user: { select: { email: true, isActive: true } } },
    });
  });
}

export async function assignTeacherSubject(data: {
  teacherId: string;
  subjectId: string;
  section?: string;
}) {
  return prisma.$transaction(async (tx) => {
    // PostgreSQL permits duplicate NULL sections in a compound unique key.
    await tx.$queryRaw`SELECT id FROM subjects WHERE id = ${data.subjectId} FOR UPDATE`;
    const assignment = { ...data, section: data.section ?? null };
    return (await tx.teacherSubject.findFirst({ where: assignment })) ??
      tx.teacherSubject.create({ data: assignment });
  });
}

export async function enrollStudentInSubject(data: { studentId: string; subjectId: string }) {
  return prisma.$transaction(async (tx) => {
    await tx.$queryRaw`SELECT id FROM students WHERE id = ${data.studentId} FOR UPDATE`;
    const student = await tx.student.findUniqueOrThrow({ where: { id: data.studentId } });
    const subject = await tx.subject.findUniqueOrThrow({ where: { id: data.subjectId } });
    if (student.status !== 'ACTIVE' || student.semester !== subject.semester) {
      throw new ConflictError('Select an active student in the subject’s semester', 'ENROLLMENT_MISMATCH');
    }
    const where = { studentId_subjectId: data };
    const enrollment = await tx.studentSubjectEnrollment.findUnique({ where });
    if (enrollment?.active) return enrollment;
    return enrollment
      ? tx.studentSubjectEnrollment.update({ where, data: { active: true, enrolledAt: new Date() } })
      : tx.studentSubjectEnrollment.create({ data });
  });
}

export async function listSubjectMembers(subjectId: string) {
  const [enrollments, assignments] = await Promise.all([
    prisma.studentSubjectEnrollment.findMany({
      where: { subjectId, active: true },
      select: { id: true, student: { select: { id: true, fullName: true, studentCode: true, section: true } } },
      orderBy: { student: { fullName: 'asc' } },
    }),
    prisma.teacherSubject.findMany({
      where: { subjectId },
      select: { id: true, section: true, teacher: { select: { id: true, fullName: true } } },
      orderBy: { teacher: { fullName: 'asc' } },
    }),
  ]);
  return { enrollments, assignments };
}

export async function updateTeacherAssignment(id: string, section: string | null) {
  return prisma.$transaction(async (tx) => {
    const current = await tx.teacherSubject.findUniqueOrThrow({ where: { id } });
    await tx.$queryRaw`SELECT id FROM subjects WHERE id = ${current.subjectId} FOR UPDATE`;
    const duplicate = await tx.teacherSubject.findFirst({
      where: { teacherId: current.teacherId, subjectId: current.subjectId, section, id: { not: id } },
    });
    if (duplicate) throw new ConflictError('This teacher already has that section assignment');
    return tx.teacherSubject.update({ where: { id }, data: { section } });
  });
}

export function removeTeacherAssignment(id: string) {
  return prisma.teacherSubject.delete({ where: { id } });
}

export async function endStudentEnrollment(id: string) {
  return prisma.$transaction(async (tx) => {
    const { studentId } = await tx.studentSubjectEnrollment.findUniqueOrThrow({ where: { id } });
    await tx.$queryRaw`SELECT id FROM students WHERE id = ${studentId} FOR UPDATE`;
    const enrollment = await tx.studentSubjectEnrollment.findUniqueOrThrow({
      where: { id },
      include: { student: { select: { semester: true, section: true } } },
    });
    if (!enrollment.active) return enrollment;

    // Save inferred absences for completed sessions so changing an enrollment
    // does not erase the student's attendance history.
    const missed = await tx.attendanceSession.findMany({
      where: {
        ...finishedAttendanceSession(),
        subjectId: enrollment.subjectId,
        semester: enrollment.student.semester,
        section: enrollment.student.section,
        startTime: { gte: enrollment.enrolledAt },
        attendanceRecords: { none: { studentId } },
      },
      select: { id: true, startTime: true },
    });
    if (missed.length > 0) {
      await tx.attendanceRecord.createMany({
        data: missed.map((session) => ({
          sessionId: session.id, studentId, status: 'ABSENT', markedAt: session.startTime,
        })),
        skipDuplicates: true,
      });
    }
    return tx.studentSubjectEnrollment.update({ where: { id }, data: { active: false } });
  });
}

// ---------------------------------------------------------------------------
// Policy
// ---------------------------------------------------------------------------

export async function getPolicy(departmentId?: string) {
  const scope = departmentId ? 'DEPARTMENT' : 'GLOBAL';
  const policy = await prisma.attendanceRule.findFirst({
    where: { scope, departmentId: departmentId ?? null },
  });
  if (policy) return policy;
  if (departmentId) return getPolicy(undefined);
  return prisma.attendanceRule.create({ data: { scope: 'GLOBAL' } });
}

export async function upsertPolicy(input: {
  scope: 'GLOBAL' | 'DEPARTMENT';
  departmentId?: string;
  [key: string]: unknown;
}) {
  const { scope, departmentId, ...rest } = input;
  // PostgreSQL unique constraints treat NULL values as distinct, and Prisma's
  // nullable compound selector cannot be used safely for the global rule.
  // Read by the nullable columns, then update/create by the concrete row ID.
  const existing = await prisma.attendanceRule.findFirst({
    where: { scope, departmentId: departmentId ?? null },
  });
  if (existing) {
    return prisma.attendanceRule.update({ where: { id: existing.id }, data: rest });
  }
  return prisma.attendanceRule.create({
    data: { scope, departmentId: departmentId ?? null, ...rest },
  });
}

// ---------------------------------------------------------------------------
// Dashboard overview
// ---------------------------------------------------------------------------

export async function getAdminDashboard() {
  const [totalStudents, totalTeachers, totalDepartments, activeSessions, today, lowAttendance] =
    await Promise.all([
      prisma.student.count({ where: { status: 'ACTIVE' } }),
      prisma.teacher.count(),
      prisma.department.count(),
      prisma.attendanceSession.count({ where: { status: 'ACTIVE' } }),
      prisma.attendanceRecord.count({
        where: { markedAt: { gte: new Date(new Date().setHours(0, 0, 0, 0)) }, status: 'PRESENT' },
      }),
      computeLowAttendanceCount(),
    ]);

  return {
    totalStudents,
    totalTeachers,
    totalDepartments,
    activeSessions,
    todayAttendance: today,
    lowAttendanceStudents: lowAttendance,
  };
}

async function computeLowAttendanceCount(): Promise<number> {
  const policy = await getPolicy();
  const students = await prisma.student.findMany({
    where: { status: 'ACTIVE' },
    select: { id: true, semester: true, section: true },
  });

  let lowCount = 0;
  for (const student of students) {
    const { total, percentage } = await getOverallAttendance(student);
    if (total > 0 && percentage < policy.minAttendancePercentage) lowCount += 1;
  }
  return lowCount;
}
