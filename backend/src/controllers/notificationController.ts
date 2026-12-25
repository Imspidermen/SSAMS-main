import { Request, Response } from 'express';
import { asyncHandler } from '../utils/asyncHandler';
import * as notificationService from '../services/notificationService';
import { prisma } from '../db/prisma';
import { isPushEndpoint, pushPublicKey } from '../services/pushService';
import { AppError } from '../utils/errors';
import { z } from 'zod';

const subscriptionSchema = z.object({
  endpoint: z.string().url().refine(isPushEndpoint),
  keys: z.object({ p256dh: z.string().regex(/^[A-Za-z0-9_-]+$/), auth: z.string().regex(/^[A-Za-z0-9_-]+$/) }),
});

export const pushKey = asyncHandler(async (_req: Request, res: Response) => {
  res.json({ success: true, data: { publicKey: pushPublicKey } });
});

export const subscribe = asyncHandler(async (req: Request, res: Response) => {
  const parsed = subscriptionSchema.safeParse(req.body);
  if (!parsed.success || !pushPublicKey) throw new AppError('PUSH_INVALID', 'Push subscription is unavailable or invalid.', 400);
  const { endpoint, keys } = parsed.data;
  await prisma.pushSubscription.upsert({
    where: { endpoint },
    create: { userId: req.user!.id, endpoint, ...keys },
    update: { userId: req.user!.id, ...keys },
  });
  res.json({ success: true, data: { subscribed: true } });
});

export const unsubscribe = asyncHandler(async (req: Request, res: Response) => {
  if (typeof req.body.endpoint !== 'string') throw new AppError('PUSH_INVALID', 'Endpoint is required.', 400);
  await prisma.pushSubscription.deleteMany({ where: { userId: req.user!.id, endpoint: req.body.endpoint } });
  res.json({ success: true, data: { subscribed: false } });
});

export const list = asyncHandler(async (req: Request, res: Response) => {
  const data = await notificationService.listNotifications(req.user!.id);
  const unread = await notificationService.unreadCount(req.user!.id);
  res.json({ success: true, data: { items: data, unreadCount: unread } });
});

export const markRead = asyncHandler(async (req: Request, res: Response) => {
  await notificationService.markNotificationRead(req.user!.id, req.params.id);
  res.json({ success: true, data: { message: 'Marked as read' } });
});

export const markAllRead = asyncHandler(async (req: Request, res: Response) => {
  await notificationService.markAllNotificationsRead(req.user!.id);
  res.json({ success: true, data: { message: 'All notifications marked as read' } });
});
