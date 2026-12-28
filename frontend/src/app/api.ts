const BASE_URL = import.meta.env.VITE_APP_BASE_URL ?? ''

export class HttpError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

async function fetchResponse(path: string, options: RequestInit = {}): Promise<Response> {
  let response: Response
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      ...options,
      credentials: 'include',
    })
  } catch (error) {
    if (error instanceof TypeError && !options.signal?.aborted) {
      throw new Error('Unable to connect. Check your connection and try again.')
    }
    throw error
  }

  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null)
    if (body && typeof body === 'object' && 'detail' in body && typeof body.detail === 'string') {
      throw new HttpError(body.detail, response.status)
    }
    throw new HttpError(`Request failed (${response.status})`, response.status)
  }

  return response
}

export async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetchResponse(path, options)
  return response.json() as Promise<T>
}

async function writeOptions(
  method: 'POST' | 'PUT' | 'PATCH' | 'DELETE',
  body?: object,
): Promise<RequestInit> {
  const { csrf_token } = await request<{ csrf_token: string }>('/csrf-token')
  return {
    method,
    headers: {
      ...(body === undefined ? {} : { 'Content-Type': 'application/json' }),
      'X-CSRF-Token': csrf_token,
    },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  }
}

export async function write<T>(
  path: string,
  method: 'POST' | 'PUT' | 'PATCH' | 'DELETE',
  body?: object,
): Promise<T> {
  return request<T>(path, await writeOptions(method, body))
}

export async function upload<T>(path: string, body: FormData): Promise<T> {
  const options = await writeOptions('POST')
  return request<T>(path, { ...options, body })
}

export async function deleteNoContent(path: string): Promise<void> {
  const response = await fetchResponse(path, await writeOptions('DELETE'))
  if (response.status !== 204) throw new Error(`Expected no content (${response.status})`)
}

export const post = <T>(path: string, body: object) => write<T>(path, 'POST', body)
