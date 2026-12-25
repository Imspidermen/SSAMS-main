import { api } from './api';

export function pushSupported() {
  return window.isSecureContext && 'serviceWorker' in navigator &&
    'PushManager' in window && 'Notification' in window;
}

function applicationKey(value: string) {
  const base64 = value.replace(/-/g, '+').replace(/_/g, '/');
  const bytes = atob(base64.padEnd(Math.ceil(base64.length / 4) * 4, '='));
  return Uint8Array.from(bytes, (character) => character.charCodeAt(0));
}

export async function enableClassPush(requestPermission: boolean) {
  if (!pushSupported()) throw new Error('This browser does not support web push.');
  const permission = requestPermission ? await Notification.requestPermission() : Notification.permission;
  if (permission !== 'granted') throw new Error('Allow notifications in your browser settings.');
  const { publicKey } = await api.get<{ publicKey: string | null }>('/notifications/push/key');
  if (!publicKey) throw new Error('Class push notifications are not configured on the server.');
  const registration = await navigator.serviceWorker.register('/push-worker.js');
  await navigator.serviceWorker.ready;
  const subscription = await registration.pushManager.getSubscription() ??
    await registration.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: applicationKey(publicKey) });
  await api.post('/notifications/push/subscribe', subscription.toJSON());
}

export async function disableClassPush() {
  const registration = await navigator.serviceWorker.getRegistration('/push-worker.js');
  const subscription = await registration?.pushManager.getSubscription();
  if (!subscription) return;
  await api.post('/notifications/push/unsubscribe', { endpoint: subscription.endpoint });
  await subscription.unsubscribe();
}
