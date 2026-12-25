-- SFace embeddings are 128-dimensional and cannot be compared with the
-- previous handcrafted descriptor. Clear those descriptors so students
-- enroll again using the new matcher.
DELETE FROM "face_embeddings";
UPDATE "face_profiles"
SET "status" = 'NOT_ENROLLED',
    "sampleCount" = 0,
    "enrolledAt" = NULL,
    "updatedAt" = CURRENT_TIMESTAMP;

-- OpenCV SFace uses cosine similarity; 0.363 is its recommended starting
-- threshold. Preserve any threshold explicitly customized by an admin.
UPDATE "attendance_rules"
SET "faceMatchThreshold" = 0.363
WHERE "faceMatchThreshold" = 0.62;
