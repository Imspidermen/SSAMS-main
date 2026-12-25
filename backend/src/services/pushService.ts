import webpush from 'web-push';
import { env } from '../config/env';
import { prisma } from '../db/prisma';
import { logger } from '../utils/logger';

export const pushPublicKey = env.VAPID_PUBLIC_KEY && env.VAPID_PRIVATE_KEY
  ? env.VAPID_PUBLIC_KEY : null;

export function isPushEndpoint(endpoint: string) {
  try {
    const url = new URL(endpoint);
    const hosts = ['fcm.googleapis.com', 'updates.push.services.mozilla.com', 'web.push.apple.com', 'notify.windows.com'];
    return url.protocol === 'https:' && !url.port && !url.username && !url.password &&
      hosts.some((host) => url.hostname === host || url.hostname.endsWith(`.${host}`));
  } catch {
    return false;
  }
}

export async function sendSessionPush(userIds: string[], title: string, message: string) {
  const privateKey = env.VAPID_PRIVATE_KEY;
  if (!pushPublicKey || !privateKey || userIds.length === 0) return;
  const subscriptions = await prisma.pushSubscription.findMany({ where: { userId: { in: userIds } } });
  await Promise.all(subscriptions.map(async (subscription) => {
    try {
      await webpush.sendNotification({
        endpoint: subscription.endpoint,
        keys: { p256dh: subscription.p256dh, auth: subscription.auth },
      }, JSON.stringify({ title, body: message, url: '/student/attendance' }), {
        vapidDetails: { subject: env.VAPID_SUBJECT, publicKey: pushPublicKey, privateKey },
        TTL: 300,
        timeout: 10000,
      });
    } catch (error) {
      const status = (error as { statusCode?: number }).statusCode;
      if (status === 404 || status === 410) {
        await prisma.pushSubscription.deleteMany({ where: { id: subscription.id } });
      } else {
        logger.warn({ status }, 'Could not deliver class push notification');
      }
    }
  }));
}
