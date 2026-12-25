import type {
  AdminDashboard,
  AssignTeacherSubjectRequest,
  AttendancePolicy,
  AuditLog,
  Classroom,
  Course,
  CreateClassroomRequest,
  CreateCourseRequest,
  CreateDepartmentRequest,
  CreateStudentRequest,
  CreateStudentResult,
  CreateSubjectRequest,
  CreateTeacherRequest,
  CreateTeacherResult,
  Department,
  EnrollStudentSubjectRequest,
  Paginated,
  Student,
  StudentListParams,
  StudentSubjectEnrollment,
  Subject,
  Teacher,
  TeacherSubject,
  UpdateClassroomRequest,
  UpdatePolicyRequest,
  UpdateStudentRequest,
} from '@/types';
import { api, compactParams } from './api';

/* -------------------------------- Dashboard ------------------------------ */

export function getAdminDashboard(): Promise<AdminDashboard> {
  return api.get<AdminDashboard>('/admin/dashboard');
}

/* ------------------------------ Departments ------------------------------ */

export function listDepartments(): Promise<Department[]> {
  return api.get<Department[]>('/admin/departments');
}

export function createDepartment(payload: CreateDepartmentRequest): Promise<Department> {
  return api.post<Department>('/admin/departments', payload);
}

export function updateDepartment(id: string, payload: CreateDepartmentRequest) {
  return api.patch<Department>(`/admin/departments/${id}`, payload);
}

/* --------------------------------- Courses -------------------------------- */

export function listCourses(): Promise<Course[]> {
  return api.get<Course[]>('/admin/courses');
}

export function createCourse(payload: CreateCourseRequest): Promise<Course> {
  return api.post<Course>('/admin/courses', payload);
}

export function updateCourse(id: string, payload: CreateCourseRequest) {
  return api.patch<Course>(`/admin/courses/${id}`, payload);
}

/* -------------------------------- Subjects -------------------------------- */

export function listSubjects(filters?: {
  departmentId?: string;
  semester?: number;
}): Promise<Subject[]> {
  return api.get<Subject[]>('/admin/subjects', { params: compactParams(filters) });
}

export function createSubject(payload: CreateSubjectRequest): Promise<Subject> {
  return api.post<Subject>('/admin/subjects', payload);
}

export function updateSubject(id: string, payload: Omit<CreateSubjectRequest, 'courseId'> & { courseId: string | null }) {
  return api.patch<Subject>(`/admin/subjects/${id}`, payload);
}

export interface SubjectMembers {
  enrollments: { id: string; student: Pick<Student, 'id' | 'fullName' | 'studentCode' | 'section'> }[];
  assignments: { id: string; section: string | null; teacher: Pick<Teacher, 'id' | 'fullName'> }[];
}

export function getSubjectMembers(id: string) {
  return api.get<SubjectMembers>(`/admin/subjects/${id}/members`);
}

export function updateTeacherAssignment(id: string, section: string | null) {
  return api.patch<TeacherSubject>(`/admin/subject-assignments/${id}`, { section });
}

export function removeTeacherAssignment(id: string) {
  return api.delete<TeacherSubject>(`/admin/subject-assignments/${id}`);
}

export function endStudentEnrollment(id: string) {
  return api.post<StudentSubjectEnrollment>(`/admin/subject-enrollments/${id}/end`);
}

export function assignTeacherSubject(
  payload: AssignTeacherSubjectRequest,
): Promise<TeacherSubject> {
  return api.post<TeacherSubject>('/admin/subjects/assign-teacher', payload);
}

export function enrollStudentInSubject(
  payload: EnrollStudentSubjectRequest,
): Promise<StudentSubjectEnrollment> {
  return api.post<StudentSubjectEnrollment>('/admin/subjects/enroll-student', payload);
}

/* ------------------------------- Classrooms ------------------------------- */

export function listClassrooms(): Promise<Classroom[]> {
  return api.get<Classroom[]>('/admin/classrooms');
}

export function createClassroom(payload: CreateClassroomRequest): Promise<Classroom> {
  return api.post<Classroom>('/admin/classrooms', payload);
}

export function updateClassroom(id: string, payload: UpdateClassroomRequest): Promise<Classroom> {
  return api.patch<Classroom>(`/admin/classrooms/${id}`, payload);
}

/* -------------------------------- Students -------------------------------- */

export function listStudents(params?: StudentListParams): Promise<Paginated<Student>> {
  return api.get<Paginated<Student>>('/admin/students', { params: compactParams(params) });
}

export function createStudent(payload: CreateStudentRequest): Promise<CreateStudentResult> {
  return api.post<CreateStudentResult>('/admin/students', payload);
}

export function updateStudent(id: string, payload: UpdateStudentRequest): Promise<Student> {
  return api.patch<Student>(`/admin/students/${id}`, payload);
}

export function deactivateStudent(id: string): Promise<Student> {
  return api.post<Student>(`/admin/students/${id}/deactivate`);
}

export function reactivateStudent(id: string): Promise<Student> {
  return api.post<Student>(`/admin/students/${id}/reactivate`);
}

/** Clears a student's face embeddings so they can re-enrol (admin only). */
export function resetStudentFace(id: string): Promise<{ status: string }> {
  return api.post<{ status: string }>(`/admin/students/${id}/reset-face`);
}

export function getStudent(id: string): Promise<Student> {
  return api.get<Student>(`/admin/students/${id}`);
}

/* -------------------------------- Teachers -------------------------------- */

export function listTeachers(params?: {
  page?: number;
  pageSize?: number;
  search?: string;
}): Promise<Paginated<Teacher>> {
  return api.get<Paginated<Teacher>>('/admin/teachers', { params: compactParams(params) });
}

export function createTeacher(payload: CreateTeacherRequest): Promise<CreateTeacherResult> {
  return api.post<CreateTeacherResult>('/admin/teachers', payload);
}

export function updateTeacher(id: string, payload: CreateTeacherRequest) {
  return api.patch<Teacher>(`/admin/teachers/${id}`, payload);
}

/* --------------------------------- Policy --------------------------------- */

export function getPolicy(departmentId?: string): Promise<AttendancePolicy> {
  return api.get<AttendancePolicy>('/admin/policy', { params: compactParams({ departmentId }) });
}

export function updatePolicy(payload: UpdatePolicyRequest): Promise<AttendancePolicy> {
  return api.put<AttendancePolicy>('/admin/policy', payload);
}

/* ------------------------------- Audit logs ------------------------------- */

export function listAuditLogs(params?: {
  page?: number;
  pageSize?: number;
}): Promise<Paginated<AuditLog>> {
  return api.get<Paginated<AuditLog>>('/admin/audit-logs', { params: compactParams(params) });
}
