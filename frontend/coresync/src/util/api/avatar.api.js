// @ts-check
import { ApiError, networkErrorMessage } from './client';
import { apiCall } from './typed';

/**
 * Avatar upload (I-05.12): ask for a presigned upload, PUT the file straight to storage (S3 or the API's signed
 * GridFS URL: no session needed), then confirm, which re-encodes it. Resolves `{avatar_url}`.
 */
export const AVATAR_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
export const AVATAR_MAX_BYTES = 2 * 1024 * 1024;

export async function uploadAvatar(userId, token, file, { fetchImpl = fetch } = {}) {
  const { upload, upload_id: uploadId } = /** @type {any} */ (await apiCall('post', '/api/v1/users/{user_id}/avatar/upload-url', {
    path: { user_id: userId }, token, body: { content_type: file.type, size: file.size },
  }));
  let response;
  try {
    response = await fetchImpl(upload.url, { method: upload.method || 'PUT', headers: upload.headers, body: file,
      credentials: 'omit' });
  } catch (e) {
    throw new ApiError(networkErrorMessage(), { status: 0 });
  }
  if (!response.ok) throw new ApiError(networkErrorMessage(), { status: response.status, code: 'UPLOAD_FAILED' });
  return apiCall('post', '/api/v1/users/{user_id}/avatar/confirm', { path: { user_id: userId }, token, body: { upload_id: uploadId } });
}

export function deleteAvatarAPICall(userId, token) {
  return apiCall('delete', '/api/v1/users/{user_id}/avatar', { path: { user_id: userId }, token });
}
