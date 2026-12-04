import { ApiError, networkErrorMessage, request } from './client';

/**
 * Avatar upload (I-05.12): ask for a presigned upload, PUT the file straight to storage (S3 or the API's signed
 * GridFS URL: no session needed), then confirm, which re-encodes it. Resolves `{avatar_url}`.
 */
export const AVATAR_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
export const AVATAR_MAX_BYTES = 2 * 1024 * 1024;

export async function uploadAvatar(userId, token, file, { fetchImpl = fetch } = {}) {
  const { upload, upload_id: uploadId } = await request('POST', `/users/${userId}/avatar/upload-url`, {
    token, body: { content_type: file.type, size: file.size },
  });
  let response;
  try {
    response = await fetchImpl(upload.url, { method: upload.method || 'PUT', headers: upload.headers, body: file,
      credentials: 'omit' });
  } catch (e) {
    throw new ApiError(networkErrorMessage(), { status: 0 });
  }
  if (!response.ok) throw new ApiError(networkErrorMessage(), { status: response.status, code: 'UPLOAD_FAILED' });
  return request('POST', `/users/${userId}/avatar/confirm`, { token, body: { upload_id: uploadId } });
}

export function deleteAvatarAPICall(userId, token) {
  return request('DELETE', `/users/${userId}/avatar`, { token });
}
