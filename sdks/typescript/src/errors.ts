export class LeelaError extends Error {
  constructor(message: string, options?: { cause?: unknown }) {
    super(message, options);
    this.name = new.target.name;
    Object.setPrototypeOf(this, new.target.prototype);
  }
}

export class LeelaConfigError extends LeelaError {
  constructor(message: string) {
    super(message);
  }
}

export interface LeelaApiErrorInit {
  status: number;
  message: string;
  code?: string;
  details?: unknown;
  requestId?: string;
}

export class LeelaApiError extends LeelaError {
  public readonly status: number;
  public readonly code?: string;
  public readonly details?: unknown;
  public readonly requestId?: string;

  constructor(init: LeelaApiErrorInit) {
    super(init.message);
    this.status = init.status;
    this.code = init.code;
    this.details = init.details;
    this.requestId = init.requestId;
  }
}

export class LeelaAuthError extends LeelaApiError {
  constructor(init: LeelaApiErrorInit) {
    super(init);
  }
}

export class LeelaQuotaError extends LeelaApiError {
  constructor(init: LeelaApiErrorInit) {
    super(init);
  }
}

export class LeelaRateLimitError extends LeelaApiError {
  public readonly retryAfterSeconds?: number;

  constructor(init: LeelaApiErrorInit & { retryAfterSeconds?: number }) {
    super(init);
    this.retryAfterSeconds = init.retryAfterSeconds;
  }
}

export class LeelaValidationError extends LeelaApiError {
  constructor(init: LeelaApiErrorInit) {
    super(init);
  }
}
