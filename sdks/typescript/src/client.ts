import { LeelaConfigError, LeelaError } from "./errors.js";
import {
  DEFAULT_TIMEOUT_MS,
  normalizeBaseUrl,
  requestJson,
  requestRaw,
  resolveFetch,
  type HttpTransportConfig,
} from "./http.js";
import { parseSseStream } from "./sse.js";
import type {
  ActionConfirmRequest,
  ActionConfirmResponse,
  AgentInvokeRequest,
  AgentInvokeResponse,
  AgentStreamEvent,
  BestPracticesResponse,
  ChatSessionState,
  LeelaClientOptions,
  ListPausedSessionsParams,
  ModelCatalogResponse,
  PausedSessionsResponse,
  RagDocumentSummary,
  RagIngestRequest,
  RagIngestResponse,
  RagListDocumentsParams,
  RagQueryRequest,
  RagQueryResponse,
  RequestOptions,
  SessionHumanReplyRequest,
  SessionHumanReplyResponse,
  SessionPauseRequest,
  SessionScopeParams,
} from "./types.js";

function withOptimizedInvokeDefaults(request: AgentInvokeRequest): AgentInvokeRequest {
  const payload: AgentInvokeRequest = { ...request };
  if (payload.enable_google_search === undefined) {
    payload.enable_google_search = false;
  }
  if (
    payload.enable_session_memory === undefined &&
    payload.session_id &&
    (!payload.history || payload.history.length === 0)
  ) {
    payload.enable_session_memory = true;
  }
  return payload;
}

/**
 * Server-side client for Leela Core (`lk_live_...` / `lk_test_...`).
 * Never use this client in browsers or mobile apps — use `LeelaPublicChatClient` instead.
 */
export class LeelaClient {
  private readonly transport: HttpTransportConfig;

  public readonly agents: {
    invoke: (
      request: AgentInvokeRequest,
      options?: RequestOptions
    ) => Promise<AgentInvokeResponse>;
    stream: (
      request: AgentInvokeRequest,
      options?: RequestOptions
    ) => AsyncGenerator<AgentStreamEvent, void, void>;
    confirmAction: (
      request: ActionConfirmRequest,
      options?: RequestOptions
    ) => Promise<ActionConfirmResponse>;
    clearSession: (
      sessionId: string,
      options?: RequestOptions
    ) => Promise<Record<string, unknown>>;
    listPausedSessions: (
      params?: ListPausedSessionsParams,
      options?: RequestOptions
    ) => Promise<PausedSessionsResponse>;
    getSessionState: (
      sessionId: string,
      params?: SessionScopeParams,
      options?: RequestOptions
    ) => Promise<ChatSessionState>;
    pauseSession: (
      sessionId: string,
      request?: SessionPauseRequest,
      params?: SessionScopeParams,
      options?: RequestOptions
    ) => Promise<ChatSessionState>;
    resumeSession: (
      sessionId: string,
      params?: SessionScopeParams,
      options?: RequestOptions
    ) => Promise<ChatSessionState>;
    sendHumanReply: (
      sessionId: string,
      request: SessionHumanReplyRequest,
      params?: SessionScopeParams,
      options?: RequestOptions
    ) => Promise<SessionHumanReplyResponse>;
  };

  public readonly rag: {
    ingest: (
      request: RagIngestRequest,
      options?: RequestOptions
    ) => Promise<RagIngestResponse>;
    query: (
      request: RagQueryRequest,
      options?: RequestOptions
    ) => Promise<RagQueryResponse>;
    listDocuments: (
      params?: RagListDocumentsParams,
      options?: RequestOptions
    ) => Promise<RagDocumentSummary[]>;
    deleteDocument: (
      documentId: string,
      options?: RequestOptions
    ) => Promise<Record<string, unknown>>;
  };

  public readonly models: {
    list: (options?: RequestOptions) => Promise<ModelCatalogResponse>;
  };

  public readonly bestPractices: {
    get: (
      lang?: "es" | "en",
      options?: RequestOptions
    ) => Promise<BestPracticesResponse>;
  };

  constructor(options: LeelaClientOptions) {
    const apiKey = options.apiKey?.trim();
    if (!apiKey) {
      throw new LeelaConfigError("`apiKey` is required to initialize LeelaClient.");
    }
    if (apiKey.startsWith("lk_pub_")) {
      throw new LeelaConfigError(
        "Public keys (`lk_pub_`) cannot be used with LeelaClient. Use `LeelaPublicChatClient` instead."
      );
    }

    this.transport = {
      baseUrl: normalizeBaseUrl(options.baseUrl),
      timeoutMs: options.timeoutMs ?? DEFAULT_TIMEOUT_MS,
      fetchImpl: resolveFetch(options.fetch),
      defaultHeaders: {
        ...options.defaultHeaders,
        "X-API-Key": apiKey,
      },
    };

    this.agents = {
      invoke: (request, reqOptions) =>
        requestJson<AgentInvokeResponse>(this.transport, {
          method: "POST",
          path: "/api/v1/agents/invoke",
          body: withOptimizedInvokeDefaults(request),
          options: reqOptions,
        }),

      stream: async function* (
        this: LeelaClient,
        request: AgentInvokeRequest,
        reqOptions?: RequestOptions
      ) {
        const { response, cleanup } = await requestRaw(this.transport, {
          method: "POST",
          path: "/api/v1/agents/stream",
          body: withOptimizedInvokeDefaults(request),
          accept: "text/event-stream",
          options: reqOptions,
        });
        try {
          if (!response.body) {
            throw new LeelaError("Streaming response did not include a readable body.");
          }
          for await (const evt of parseSseStream<Record<string, unknown>>(
            response.body,
            reqOptions?.signal
          )) {
            yield evt;
          }
        } finally {
          cleanup();
        }
      }.bind(this),

      confirmAction: (request, reqOptions) =>
        requestJson<ActionConfirmResponse>(this.transport, {
          method: "POST",
          path: "/api/v1/agents/confirm-action",
          body: request,
          options: reqOptions,
        }),

      clearSession: (sessionId, reqOptions) =>
        requestJson<Record<string, unknown>>(this.transport, {
          method: "DELETE",
          path: `/api/v1/agents/sessions/${encodeURIComponent(sessionId)}`,
          options: reqOptions,
        }),

      listPausedSessions: (params, reqOptions) =>
        requestJson<PausedSessionsResponse>(this.transport, {
          method: "GET",
          path: "/api/v1/agents/sessions/paused",
          query: params
            ? {
                limit: params.limit,
                project_id: params.project_id,
                tenant_id: params.tenant_id,
              }
            : undefined,
          options: reqOptions,
        }),

      getSessionState: (sessionId, params, reqOptions) =>
        requestJson<ChatSessionState>(this.transport, {
          method: "GET",
          path: `/api/v1/agents/sessions/${encodeURIComponent(sessionId)}/state`,
          query: params
            ? {
                project_id: params.project_id,
                tenant_id: params.tenant_id,
              }
            : undefined,
          options: reqOptions,
        }),

      pauseSession: (sessionId, request, params, reqOptions) =>
        requestJson<ChatSessionState>(this.transport, {
          method: "POST",
          path: `/api/v1/agents/sessions/${encodeURIComponent(sessionId)}/pause`,
          query: params
            ? {
                project_id: params.project_id,
                tenant_id: params.tenant_id,
              }
            : undefined,
          body: request ?? {},
          options: reqOptions,
        }),

      resumeSession: (sessionId, params, reqOptions) =>
        requestJson<ChatSessionState>(this.transport, {
          method: "POST",
          path: `/api/v1/agents/sessions/${encodeURIComponent(sessionId)}/resume`,
          query: params
            ? {
                project_id: params.project_id,
                tenant_id: params.tenant_id,
              }
            : undefined,
          options: reqOptions,
        }),

      sendHumanReply: (sessionId, request, params, reqOptions) =>
        requestJson<SessionHumanReplyResponse>(this.transport, {
          method: "POST",
          path: `/api/v1/agents/sessions/${encodeURIComponent(sessionId)}/human-reply`,
          query: params
            ? {
                project_id: params.project_id,
                tenant_id: params.tenant_id,
              }
            : undefined,
          body: request,
          options: reqOptions,
        }),
    };

    this.rag = {
      ingest: (request, reqOptions) =>
        requestJson<RagIngestResponse>(this.transport, {
          method: "POST",
          path: "/api/v1/rag/documents",
          body: request,
          options: reqOptions,
        }),

      query: (request, reqOptions) =>
        requestJson<RagQueryResponse>(this.transport, {
          method: "POST",
          path: "/api/v1/rag/query",
          body: request,
          options: reqOptions,
        }),

      listDocuments: (params, reqOptions) =>
        requestJson<RagDocumentSummary[]>(this.transport, {
          method: "GET",
          path: "/api/v1/rag/documents",
          query: params
            ? {
                namespace: params.namespace,
                include_global: params.include_global,
                project_id: params.project_id,
                tenant_id: params.tenant_id,
              }
            : undefined,
          options: reqOptions,
        }),

      deleteDocument: (documentId, reqOptions) =>
        requestJson<Record<string, unknown>>(this.transport, {
          method: "DELETE",
          path: `/api/v1/rag/documents/${encodeURIComponent(documentId)}`,
          options: reqOptions,
        }),
    };

    this.models = {
      list: (reqOptions) =>
        requestJson<ModelCatalogResponse>(this.transport, {
          method: "GET",
          path: "/api/v1/models",
          options: reqOptions,
        }),
    };

    this.bestPractices = {
      get: (lang = "es", reqOptions) =>
        requestJson<BestPracticesResponse>(this.transport, {
          method: "GET",
          path: "/api/v1/best-practices",
          query: { lang },
          options: reqOptions,
        }),
    };
  }
}
