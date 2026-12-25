import type { Prisma } from '@prisma/client';

export function finishedAttendanceSession(now = new Date()): Prisma.AttendanceSessionWhereInput {
  return { OR: [{ status: 'ENDED' }, { status: 'ACTIVE', endTime: { lte: now } }] };
}
