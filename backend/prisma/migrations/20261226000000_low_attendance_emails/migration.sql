ALTER TABLE "students"
ADD COLUMN "lowAttendanceEmailsEnabled" BOOLEAN NOT NULL DEFAULT false,
ADD COLUMN "lowAttendanceEmailSentAt" TIMESTAMP(3),
ADD COLUMN "lowAttendanceEmailRetryAt" TIMESTAMP(3);
