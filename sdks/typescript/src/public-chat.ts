import { LeelaConfigError, LeelaError } from "./errors.js";
import {
  DEFAULT_BASE_URL,
  DEFAULT_TIMEOUT_MS,
  normalizeBaseUrl,
  requestJson,
  requestRaw,
  resolveFetch,
  type HttpTransportConfig,
} from "./http.js";
import { parseSseStream } from "./sse.js";
import type {
  LeelaPublicChatOptions,
  PublicChannelConfig,
  PublicChatRequest,
  PublicChatResponse,
  PublicChatStreamEvent,
  PublicChatUpdatesParams,
  PublicChatUpdatesResponse,
  RequestOptions,
} from "./types.js";

const FORBIDDEN_CLIENT_PREFIXES = ["lk_live_", "lk_test_", "lk_mcp_"] as const;

/**
 * Client-side public chat client safe for browsers and mobile apps.
 * Accepts scoped public keys (`lk_pub_...`) and/or a public channel ID (`ch_...`),
 * or points at your own backend proxy via `baseUrl`.
 */
export class LeelaPublicChatClient {
  private readonly transport: HttpTransportConfig;
  private readonly defaultChannelId?: string;

  constructor(options: LeelaPublicChatOptions = {}) {
    const publicKey = options.publicKey?.trim();
    const channelId = options.channelId?.trim();
    const baseUrl = normalizeBaseUrl(options.baseUrl);
    const usingCustomBaseUrl = Boolean(
      options.baseUrl && baseUrl !== DEFAULT_BASE_URL
    );

    if (publicKey) {
      for (const prefix of FORBIDDEN_CLIENT_PREFIXES) {
        if (publicKey.startsWith(prefix)) {
          throw new LeelaConfigError(
            `Forbidden key prefix \`${prefix}\` in LeelaPublicChatClient. ` +
              "Never expose private server or MCP keys in client apps; use a `lk_pub_` key or your own backend proxy."
          );
        }
      }
    }

    if (!publicKey && !channelId && !usingCustomBaseUrl) {
      throw new LeelaConfigError(
        "Provide `publicKey` (`lk_pub_...`), `channelId` (`ch_...`), or a custom proxy `baseUrl`."
      );
    }

    const defaultHeaders: Record<string, string> = {
      ...options.defaultHeaders,
    };
    if (publicKey) {
      defaultHeaders["X-Public-Key"] = publicKey;
    }

    this.defaultChannelId = channelId || undefined;
    this.transport = {
      baseUrl,
      timeoutMs: options.timeoutMs ?? DEFAULT_TIMEOUT_MS,
      fetchImpl: resolveFetch(options.fetch),
      defaultHeaders,
    };
  }

  public async getConfig(
    channelId?: string,
    options?: RequestOptions
  ): Promise<PublicChannelConfig> {
    const resolvedChannel = (channelId ?? this.defaultChannelId)?.trim();
    if (!resolvedChannel) {
      throw new LeelaConfigError(
        "`channelId` is required to fetch public channel config."
      );
    }
    return requestJson<PublicChannelConfig>(this.transport, {
      method: "GET",
      path: `/api/v1/public/channels/${encodeURIComponent(resolvedChannel)}/config`,
      options,
    });
  }

  public async send(
    request: PublicChatRequest,
    options?: RequestOptions
  ): Promise<PublicChatResponse> {
    const payload: PublicChatRequest = {
      ...request,
      channel_id: request.channel_id ?? this.defaultChannelId,
    };
    return requestJson<PublicChatResponse>(this.transport, {
      method: "POST",
      path: "/api/v1/public/chat",
      body: payload,
      options,
    });
  }

  public async getUpdates(
    params?: PublicChatUpdatesParams,
    options?: RequestOptions
  ): Promise<PublicChatUpdatesResponse> {
    return requestJson<PublicChatUpdatesResponse>(this.transport, {
      method: "GET",
      path: "/api/v1/public/chat/updates",
      query: {
        visitor_id: params?.visitor_id,
        channel_id: params?.channel_id ?? this.defaultChannelId,
        since: params?.since,
      },
      options,
    });
  }

  public async *stream(
    request: PublicChatRequest,
    options?: RequestOptions
  ): AsyncGenerator<PublicChatStreamEvent, void, void> {
    const payload: PublicChatRequest = {
      ...request,
      channel_id: request.channel_id ?? this.defaultChannelId,
    };
    const { response, cleanup } = await requestRaw(this.transport, {
      method: "POST",
      path: "/api/v1/public/chat/stream",
      body: payload,
      accept: "text/event-stream",
      options,
    });
    try {
      if (!response.body) {
        throw new LeelaError("Streaming response did not include a readable body.");
      }
      for await (const evt of parseSseStream<Record<string, unknown>>(
        response.body,
        options?.signal
      )) {
        yield evt;
      }
    } finally {
      cleanup();
    }
  }
}
