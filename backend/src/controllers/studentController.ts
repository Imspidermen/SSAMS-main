import { Request, Response } from 'express';
import { asyncHandler } from '../utils/asyncHandler';
import * as studentService from '../services/studentService';
import { NotFoundError } from '../utils/errors';
import { prisma } from '../db/prisma';
import { getPolicy } from '../services/adminService';

export const me = asyncHandler(async (req: Request, res: Response) => {
  const student = await studentService.getStudentByUserId(req.user!.id);
  res.json({ success: true, data: student });
});

export const myAttendance = asyncHandler(async (req: Request, res: Response) => {
  const student = await studentService.getStudentByUserId(req.user!.id);
  const policy = await getPolicy(student.departmentId);
  const attendance = await studentService.getAttendanceOverview(student, policy.minAttendancePercentage);

  res.json({
    success: true,
    data: {
      ...attendance,
      minAttendancePercentage: policy.minAttendancePercentage,
    },
  });
});

export const myHistory = asyncHandler(async (req: Request, res: Response) => {
  const student = await prisma.student.findUnique({ where: { userId: req.user!.id } });
  if (!student) throw new NotFoundError('Student profile not found');
  const history = await studentService.getAttendanceHistory(student, 500);
  res.json({ success: true, data: history });
});
