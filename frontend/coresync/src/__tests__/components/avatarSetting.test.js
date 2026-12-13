import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import AvatarSetting from '../../components/profile/AvatarSetting';
import { useAuth } from '../../context/AuthContext';
import { jsonResponse, PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const file = (type = 'image/jpeg', size = 1000) => {
  const f = new File(['x'], 'me.jpg', { type });
  Object.defineProperty(f, 'size', { value: size });
  return f;
};

beforeEach(() => {
  URL.createObjectURL = vi.fn(() => 'blob:preview');
  URL.revokeObjectURL = vi.fn();
});

describe('profile picture (I-05.12)', () => {
  test('previews, uploads straight to storage, confirms and shows the new picture', async () => {
    const setProfile = vi.fn();
    useAuth.mockReturnValue({ profile: PROFILE, setProfile });
    fetch
      .mockReturnValueOnce(jsonResponse({ upload_id: 'up-1', upload: { url: 'http://s3.test/put', method: 'PUT',
        headers: { 'Content-Type': 'image/jpeg' } } }, { status: 201 }))
      .mockReturnValueOnce(Promise.resolve({ ok: true, status: 204 }))
      .mockReturnValueOnce(jsonResponse({ avatar_url: 'http://api.test/api/v1/avatars/tok' }));
    const { container } = render(<AvatarSetting />);
    expect(screen.getByRole('button', { name: 'Upload a picture' })).toBeInTheDocument();
    userEvent.upload(container.querySelector('input[type=file]'), file());
    // B-052: a data: URL (the CSP's img-src has data:, not blob:, so a blob: preview showed as a broken image).
    expect(await screen.findByRole('img', { name: 'Preview of your new picture' })).toHaveAttribute('src', expect.stringMatching(/^data:image\/jpeg;base64,/));
    expect(URL.createObjectURL).not.toHaveBeenCalled();
    userEvent.click(screen.getByRole('button', { name: 'Save picture' }));
    await waitFor(() => expect(setProfile).toHaveBeenCalledWith({ ...PROFILE, avatar_url: 'http://api.test/api/v1/avatars/tok' }));
    const [first, put, confirm] = fetch.mock.calls;
    expect(first[0]).toMatch(/\/users\/u1\/avatar\/upload-url$/);
    expect(JSON.parse(first[1].body)).toEqual({ content_type: 'image/jpeg', size: 1000 });
    expect(put[0]).toBe('http://s3.test/put');
    expect(put[1]).toMatchObject({ method: 'PUT', credentials: 'omit', headers: { 'Content-Type': 'image/jpeg' } });
    expect(put[1].headers.Authorization).toBeUndefined();               // presigned: no session token to storage
    expect(JSON.parse(confirm[1].body)).toEqual({ upload_id: 'up-1' });
    expect(await screen.findByRole('status')).toHaveTextContent('Picture saved.');
  });

  test('wrong type and oversized files are refused before uploading', () => {
    useAuth.mockReturnValue({ profile: PROFILE, setProfile: vi.fn() });
    const { container } = render(<AvatarSetting />);
    const input = container.querySelector('input[type=file]');
    userEvent.upload(input, file('image/gif'), { applyAccept: false });
    expect(screen.getByRole('alert')).toHaveTextContent('Use a JPEG, PNG or WebP picture.');
    userEvent.upload(input, file('image/png', 3 * 1024 * 1024));
    expect(screen.getByRole('alert')).toHaveTextContent('That picture is larger than 2 MB.');
    expect(fetch).not.toHaveBeenCalled();
  });

  test('a server refusal is explained; remove goes back to the generated pattern', async () => {
    const setProfile = vi.fn();
    const profile = { ...PROFILE, avatar_url: 'http://api.test/api/v1/avatars/old' };
    useAuth.mockReturnValue({ profile, setProfile });
    fetch.mockReturnValueOnce(jsonResponse({ code: 'PAYLOAD_TOO_LARGE', message: 'too big' }, { ok: false, status: 413 }));
    const { container } = render(<AvatarSetting />);
    expect(screen.getByRole('img', { name: 'Your profile picture' })).toHaveAttribute('src', profile.avatar_url);
    userEvent.upload(container.querySelector('input[type=file]'), file());
    userEvent.click(screen.getByRole('button', { name: 'Save picture' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('That picture is larger than 2 MB.');
    userEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    fetch.mockReturnValueOnce(Promise.resolve({ ok: true, status: 204, json: () => Promise.resolve(null) }));
    userEvent.click(screen.getByRole('button', { name: 'Remove' }));
    await waitFor(() => expect(setProfile).toHaveBeenCalledWith({ ...profile, avatar_url: null }));
  });
});
