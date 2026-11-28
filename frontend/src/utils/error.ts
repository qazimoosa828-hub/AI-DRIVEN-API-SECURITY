/**
 * Safely extracts human-readable error messages from API error responses.
 * Guarantees that returned error values are strings, never raw objects or arrays,
 * preventing uncaught "Objects are not valid as a React child" crashes.
 */

export interface ExtractedError {
  message: string;
  fieldErrors: Record<string, string>;
}

export function extractErrorDetails(err: unknown, fallback = 'An unexpected error occurred'): ExtractedError {
  const result: ExtractedError = {
    message: fallback,
    fieldErrors: {},
  };

  if (!err) return result;

  if (typeof err === 'string') {
    result.message = err;
    return result;
  }

  const anyErr = err as any;
  const data = anyErr?.response?.data;
  const detail = data?.detail;
  const rawErrors = data?.errors;

  // 1. If backend returned clean errors array [{ field, message }]
  if (Array.isArray(rawErrors)) {
    for (const item of rawErrors) {
      if (item && typeof item === 'object') {
        const field = String(item.field || '');
        const msg = String(item.message || item.msg || '').replace(/^Value error,\s*/, '');
        if (field && msg) {
          result.fieldErrors[field] = msg;
        }
      }
    }
  }

  // 2. Handle detail as string
  if (typeof detail === 'string' && detail.trim()) {
    result.message = detail;
    return result;
  }

  // 3. Handle detail as array of validation error objects: [{ type, loc, msg, input, ctx }]
  if (Array.isArray(detail)) {
    const messages: string[] = [];
    for (const item of detail) {
      if (typeof item === 'string') {
        messages.push(item);
      } else if (item && typeof item === 'object') {
        const loc = Array.isArray(item.loc) ? item.loc : [];
        const field = loc.length > 0 ? String(loc[loc.length - 1]) : '';
        const msg = String(item.msg || item.message || '').replace(/^Value error,\s*/, '');
        if (field && msg) {
          result.fieldErrors[field] = msg;
          messages.push(`${field}: ${msg}`);
        } else if (msg) {
          messages.push(msg);
        }
      }
    }
    if (messages.length > 0) {
      result.message = messages.join('; ');
      return result;
    }
  }

  // 4. Handle detail as object
  if (detail && typeof detail === 'object') {
    result.message = String(detail.msg || detail.message || JSON.stringify(detail));
    return result;
  }

  // 5. Fallback to standard Axios or JavaScript error message
  const fallbackMsg = anyErr?.response?.data?.message || anyErr?.message;
  if (typeof fallbackMsg === 'string' && fallbackMsg.trim()) {
    result.message = fallbackMsg;
    return result;
  }

  return result;
}

export function getErrorMessage(err: unknown, fallback = 'An unexpected error occurred'): string {
  return extractErrorDetails(err, fallback).message;
}
