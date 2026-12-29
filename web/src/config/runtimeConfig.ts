export type RuntimeAuthConfig = {
  tenantId: string;
  clientId: string;
  redirectOrigin: string;
};

export type RuntimeConfig = {
  displayName: string;
  apiBaseUrl: string;
  auth: RuntimeAuthConfig;
};

const FORBIDDEN_SECRET_KEYS = new Set([
  'clientSecret',
  'client_secret',
  'databaseUrl',
  'database_url',
  'password',
  'apiKey',
  'api_key',
]);

let cachedConfig: RuntimeConfig = {
  displayName: 'Workspace Chat',
  apiBaseUrl: '/api',
  auth: {
    tenantId: '00000000-0000-0000-0000-000000000000',
    clientId: '00000000-0000-0000-0000-000000000000',
    redirectOrigin: 'http://localhost:8080',
  },
};

function assertNonEmptyString(value: unknown, label: string): string {
  if (typeof value !== 'string' || !value.trim()) {
    throw new Error(`Invalid runtime config: ${label} must be a non-empty string.`);
  }
  return value.trim();
}

export function validateRuntimeConfig(raw: unknown): RuntimeConfig {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
    throw new Error('Invalid runtime config: expected a JSON object.');
  }
  const obj = raw as Record<string, unknown>;

  for (const key of Object.keys(obj)) {
    if (FORBIDDEN_SECRET_KEYS.has(key)) {
      throw new Error(
        `Unsafe runtime config: secret key "${key}" is not allowed in browser config.`,
      );
    }
  }

  const displayName = assertNonEmptyString(obj.displayName, 'displayName');
  const apiBaseUrl = assertNonEmptyString(obj.apiBaseUrl, 'apiBaseUrl').replace(
    /\/+$/,
    '',
  );
  if (!apiBaseUrl.startsWith('/')) {
    throw new Error(
      'Invalid runtime config: apiBaseUrl must be a relative path starting with "/".',
    );
  }

  if (!obj.auth || typeof obj.auth !== 'object' || Array.isArray(obj.auth)) {
    throw new Error('Invalid runtime config: auth object is required.');
  }
  const authObj = obj.auth as Record<string, unknown>;
  for (const key of Object.keys(authObj)) {
    if (FORBIDDEN_SECRET_KEYS.has(key)) {
      throw new Error(
        `Unsafe runtime config: secret key "auth.${key}" is not allowed in browser config.`,
      );
    }
  }

  const tenantId = assertNonEmptyString(authObj.tenantId, 'auth.tenantId');
  const clientId = assertNonEmptyString(authObj.clientId, 'auth.clientId');
  const redirectOrigin = assertNonEmptyString(
    authObj.redirectOrigin,
    'auth.redirectOrigin',
  );

  const parsedOrigin = new URL(redirectOrigin);
  if (parsedOrigin.protocol !== 'http:' && parsedOrigin.protocol !== 'https:') {
    throw new Error(
      'Invalid runtime config: auth.redirectOrigin must use http or https.',
    );
  }

  return {
    displayName,
    apiBaseUrl,
    auth: {
      tenantId,
      clientId,
      redirectOrigin: parsedOrigin.origin,
    },
  };
}

export async function loadRuntimeConfig(): Promise<RuntimeConfig> {
  const response = await fetch('/config.json', { cache: 'no-store' });
  if (!response.ok) {
    throw new Error(`Failed to load /config.json (HTTP ${response.status}).`);
  }
  const raw: unknown = await response.json();
  const validated = validateRuntimeConfig(raw);
  cachedConfig = validated;
  document.title = validated.displayName;
  return validated;
}

export function getRuntimeConfig(): RuntimeConfig {
  return cachedConfig;
}
