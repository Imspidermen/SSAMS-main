import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Field } from '@/components/ui/Field';
import { Input } from '@/components/ui/Input';
import { Modal } from '@/components/ui/Modal';
import { endStudentEnrollment, getSubjectMembers, removeTeacherAssignment, updateTeacherAssignment } from '@/services/admin.service';
import { attendanceAffectedKeys, queryKeys } from '@/services/queryKeys';
import { describeApiError } from '@/utils/apiError';
import { useToast } from '@/hooks/useToast';
import type { Subject } from '@/types';

type Change =
  | { type: 'section'; id: string; name: string; section: string }
  | { type: 'remove-teacher' | 'end-enrollment'; id: string; name: string };

export function SubjectMembersDialog({ subject, onClose }: { subject: Subject; onClose: () => void }) {
  const client = useQueryClient();
  const toast = useToast();
  const [change, setChange] = useState<Change | null>(null);
  const members = useQuery({
    queryKey: queryKeys.admin.subjectMembers(subject.id),
    queryFn: () => getSubjectMembers(subject.id),
  });
  const save = useMutation({
    mutationFn: async (next: Change) => {
      switch (next.type) {
        case 'section': await updateTeacherAssignment(next.id, next.section.trim() || null); break;
        case 'remove-teacher': await removeTeacherAssignment(next.id); break;
        case 'end-enrollment': await endStudentEnrollment(next.id); break;
      }
    },
    onSuccess: async () => {
      await Promise.all([
        client.invalidateQueries({ queryKey: queryKeys.admin.subjectMembers(subject.id) }),
        client.invalidateQueries({ queryKey: queryKeys.teacher.subjects }),
        ...attendanceAffectedKeys.map((queryKey) => client.invalidateQueries({ queryKey })),
      ]);
      setChange(null);
      toast.success('Enrolment changes saved');
    },
  });

  const selectChange = (next: Change | null) => {
    save.reset();
    setChange(next);
  };

  return (
    <Modal
      open
      onClose={onClose}
      dismissible={!save.isPending}
      title={`Manage enrolments · ${subject.code}`}
      size="lg"
    >
      <div className="stack stack-4">
        {members.isPending ? <p>Loading teachers and students…</p> : null}
        {members.isError ? <Alert tone="error">{describeApiError(members.error)}</Alert> : null}
        {members.data ? <>
          <section className="stack stack-2">
            <h3>Assigned teachers</h3>
            {members.data.assignments.length === 0 ? <p>No teachers assigned.</p> : null}
            {members.data.assignments.map(({ id, teacher, section }) => (
              <div key={id} className="row">
                <span>{teacher.fullName} · {section ? `Section ${section}` : 'All sections'}</span>
                <Button size="sm" variant="secondary" disabled={Boolean(change)} onClick={() =>
                  selectChange({ type: 'section', id, name: teacher.fullName, section: section ?? '' })
                }>Edit section</Button>
                <Button size="sm" variant="ghost" disabled={Boolean(change)} onClick={() =>
                  selectChange({ type: 'remove-teacher', id, name: teacher.fullName })
                }>Remove</Button>
              </div>
            ))}
          </section>
          <section className="stack stack-2">
            <h3>Enrolled students</h3>
            {members.data.enrollments.length === 0 ? <p>No students enrolled.</p> : null}
            {members.data.enrollments.map(({ id, student }) => (
              <div key={id} className="row">
                <span>{student.fullName} · {student.studentCode} · Section {student.section}</span>
                <Button size="sm" variant="secondary" disabled={Boolean(change)} onClick={() =>
                  selectChange({ type: 'end-enrollment', id, name: student.fullName })
                }>End enrolment</Button>
              </div>
            ))}
          </section>
        </> : null}
        {change ? (
          <form className="stack stack-3" onSubmit={(event) => { event.preventDefault(); save.mutate(change); }}>
            {change.type === 'section' ? (
              <Field label={`Section for ${change.name}`} htmlFor="member-section" hint="Leave blank for all sections.">
                <Input id="member-section" maxLength={10} value={change.section} disabled={save.isPending}
                  onChange={(event) => setChange({ ...change, section: event.target.value })} />
              </Field>
            ) : (
              <p>{change.type === 'remove-teacher'
                ? `Remove ${change.name}’s assignment for future sessions?`
                : `End ${change.name}’s enrolment for future attendance? Existing history is retained.`}</p>
            )}
            {save.isError ? <Alert tone="error">{describeApiError(save.error)}</Alert> : null}
            <div className="row">
              <Button type="button" variant="secondary" disabled={save.isPending} onClick={() => selectChange(null)}>Cancel</Button>
              <Button type="submit" isLoading={save.isPending}>
                {change.type === 'section' ? 'Save section' : change.type === 'remove-teacher' ? 'Remove assignment' : 'Confirm end enrolment'}
              </Button>
            </div>
          </form>
        ) : null}
      </div>
    </Modal>
  );
}
