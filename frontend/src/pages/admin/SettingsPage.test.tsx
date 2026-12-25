import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, expect, it, vi } from 'vitest';
import * as adminService from '@/services/admin.service';
import { renderWithProviders } from '@/test/renderWithProviders';
import type { AttendancePolicy } from '@/types';
import { SettingsPage } from './SettingsPage';

vi.mock('@/services/admin.service', () => ({
  getPolicy: vi.fn(),
  updatePolicy: vi.fn(),
  listDepartments: vi.fn(),
}));

const globalPolicy: AttendancePolicy = {
  id: 'global-policy',
  scope: 'GLOBAL',
  departmentId: null,
  minAttendancePercentage: 75,
  defaultGeofenceRadiusM: 80,
  defaultSessionDurationMin: 15,
  maxVerificationAttempts: 3,
  livenessMandatory: true,
  blinkMandatory: true,
  faceMatchThreshold: 0.363,
  createdAt: '2026-01-01T00:00:00.000Z',
  updatedAt: '2026-01-01T00:00:00.000Z',
};

beforeEach(() => {
  vi.resetAllMocks();
  let saved = globalPolicy;
  vi.mocked(adminService.getPolicy).mockImplementation(async () => saved);
  vi.mocked(adminService.updatePolicy).mockImplementation(async (values) => {
    saved = { ...saved, ...values, departmentId: values.departmentId ?? null };
    return saved;
  });
  vi.mocked(adminService.listDepartments).mockResolvedValue([
    {
      id: '8df7813a-0868-47d7-9e92-081a3ca23012',
      name: 'Computer Science',
      code: 'CS',
      createdAt: globalPolicy.createdAt,
      updatedAt: globalPolicy.updatedAt,
    },
  ]);
});

it('saves a change made only to a verification toggle', async () => {
  const user = userEvent.setup();
  renderWithProviders(<SettingsPage />);
  const liveness = await screen.findByRole('checkbox', { name: /liveness challenge mandatory/i });
  expect(liveness).toBeChecked();

  await user.click(liveness);
  await user.click(screen.getByRole('button', { name: /save policy/i }));

  await waitFor(() => {
    expect(adminService.updatePolicy).toHaveBeenCalledWith(expect.objectContaining({
      scope: 'GLOBAL',
      livenessMandatory: false,
      blinkMandatory: true,
    }));
  });
  expect(await screen.findByText('Policy saved')).toBeInTheDocument();
  expect(liveness).not.toBeChecked();
});

it('can save the global defaults as a new department policy', async () => {
  const user = userEvent.setup();
  renderWithProviders(<SettingsPage />);
  await user.selectOptions(await screen.findByLabelText(/scope/i), 'DEPARTMENT');
  const department = await screen.findByLabelText(/^department/i);
  const save = screen.getByRole('button', { name: /save policy/i });
  expect(save).toBeDisabled();

  const departmentId = '8df7813a-0868-47d7-9e92-081a3ca23012';
  await user.selectOptions(department, departmentId);
  await user.click(await screen.findByRole('button', { name: /save policy/i }));

  await waitFor(() => {
    expect(adminService.updatePolicy).toHaveBeenCalledWith(expect.objectContaining({
      scope: 'DEPARTMENT',
      departmentId,
      minAttendancePercentage: 75,
    }));
  });
});
