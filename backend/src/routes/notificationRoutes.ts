import { Router } from 'express';
import * as notificationController from '../controllers/notificationController';
import { authenticate, authorize } from '../middleware/auth';

const router = Router();
router.use(authenticate);
router.get('/push/key', authorize('STUDENT'), notificationController.pushKey);
router.post('/push/subscribe', authorize('STUDENT'), notificationController.subscribe);
router.post('/push/unsubscribe', authorize('STUDENT'), notificationController.unsubscribe);
router.get('/', notificationController.list);
router.post('/:id/read', notificationController.markRead);
router.post('/read-all', notificationController.markAllRead);

export default router;
