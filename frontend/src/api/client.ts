import type {
  ActivityLog,
  AiStatusResponse,
  ApiErrorPayload,
  AuthResponse,
  CopilotAskResponse,
  DashboardStats,
  DemoSeedResponse,
  HealthResponse,
  PaginatedResponse,
  Product,
  ProductCreatePayload,
  ProductUpdatePayload,
  PurchaseOrder,
  PurchaseOrderCreatePayload,
  PurchaseOrderStatus,
  RagSyncResponse,
  RecommendationsResponse,
  StockAdjustmentPayload,
  Supplier,
  SupplierPayload,
  UserResponse,
  UserRole,
} from "../types/api";

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");

export class ApiClientError extends Error {
  status: number;
  code: string;
  details?: Record<string, unknown>;

  constructor(status: number, code: string, message: string, details?: Record<string, unknown>) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let payload: ApiErrorPayload | null = null;
    try {
      payload = (await response.json()) as ApiErrorPayload;
    } catch {
      payload = null;
    }
    const code = payload?.error?.code ?? `HTTP_${response.status}`;
    const message = payload?.error?.message ?? `Request failed with status ${response.status}.`;
    throw new ApiClientError(response.status, code, message, payload?.error?.details);
  }

  return (await response.json()) as T;
}

export const apiClient = {
  getHealth: () => request<HealthResponse>("/health"),

  register: (payload: {
    workspace_name: string;
    full_name: string;
    email: string;
    password: string;
  }) =>
    request<AuthResponse>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  login: (payload: { email: string; password: string }) =>
    request<AuthResponse>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getMe: (token: string) => request<UserResponse>("/api/v1/auth/me", {}, token),

  listUsers: (token: string, page = 1, pageSize = 20) =>
    request<PaginatedResponse<UserResponse>>(
      `/api/v1/auth/users?page=${page}&page_size=${pageSize}`,
      {},
      token
    ),

  createUser: (
    token: string,
    payload: { full_name: string; email: string; password: string; role: UserRole }
  ) =>
    request<UserResponse>(
      "/api/v1/auth/users",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      token
    ),

  seedDemo: () =>
    request<DemoSeedResponse>("/api/v1/demo/seed", {
      method: "POST",
    }),

  listProducts: (
    token: string,
    params: {
      page?: number;
      pageSize?: number;
      search?: string;
      category?: string;
      lowStockOnly?: boolean;
    } = {}
  ) => {
    const query = new URLSearchParams();
    query.set("page", String(params.page ?? 1));
    query.set("page_size", String(params.pageSize ?? 20));
    if (params.search?.trim()) query.set("search", params.search.trim());
    if (params.category?.trim()) query.set("category", params.category.trim());
    if (params.lowStockOnly) query.set("low_stock_only", "true");
    return request<PaginatedResponse<Product>>(`/api/v1/products?${query.toString()}`, {}, token);
  },

  listLowStockProducts: (token: string, page = 1, pageSize = 20) =>
    request<PaginatedResponse<Product>>(
      `/api/v1/products/low-stock?page=${page}&page_size=${pageSize}`,
      {},
      token
    ),

  createProduct: (token: string, payload: ProductCreatePayload) =>
    request<Product>(
      "/api/v1/products",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      token
    ),

  updateProduct: (token: string, productId: number, payload: ProductUpdatePayload) =>
    request<Product>(
      `/api/v1/products/${productId}`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      },
      token
    ),

  adjustStock: (token: string, productId: number, payload: StockAdjustmentPayload) =>
    request<Product>(
      `/api/v1/products/${productId}/adjust-stock`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      token
    ),

  deleteProduct: (token: string, productId: number) =>
    request<{ message: string }>(
      `/api/v1/products/${productId}`,
      {
        method: "DELETE",
      },
      token
    ),

  listSuppliers: (token: string, page = 1, pageSize = 50) =>
    request<PaginatedResponse<Supplier>>(
      `/api/v1/suppliers?page=${page}&page_size=${pageSize}`,
      {},
      token
    ),

  createSupplier: (token: string, payload: SupplierPayload) =>
    request<Supplier>(
      "/api/v1/suppliers",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      token
    ),

  updateSupplier: (token: string, supplierId: number, payload: Partial<SupplierPayload>) =>
    request<Supplier>(
      `/api/v1/suppliers/${supplierId}`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      },
      token
    ),

  deleteSupplier: (token: string, supplierId: number) =>
    request<{ message: string }>(
      `/api/v1/suppliers/${supplierId}`,
      {
        method: "DELETE",
      },
      token
    ),

  listOrders: (
    token: string,
    params: { page?: number; pageSize?: number; status?: PurchaseOrderStatus | "" } = {}
  ) => {
    const query = new URLSearchParams();
    query.set("page", String(params.page ?? 1));
    query.set("page_size", String(params.pageSize ?? 20));
    if (params.status) query.set("status", params.status);
    return request<PaginatedResponse<PurchaseOrder>>(
      `/api/v1/orders?${query.toString()}`,
      {},
      token
    );
  },

  createOrder: (token: string, payload: PurchaseOrderCreatePayload) =>
    request<PurchaseOrder>(
      "/api/v1/orders",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      token
    ),

  approveOrder: (token: string, orderId: number, notes?: string) =>
    request<PurchaseOrder>(
      `/api/v1/orders/${orderId}/approve`,
      {
        method: "POST",
        body: JSON.stringify({ notes: notes || null }),
      },
      token
    ),

  rejectOrder: (token: string, orderId: number, notes?: string) =>
    request<PurchaseOrder>(
      `/api/v1/orders/${orderId}/reject`,
      {
        method: "POST",
        body: JSON.stringify({ notes: notes || null }),
      },
      token
    ),

  receiveOrder: (token: string, orderId: number) =>
    request<PurchaseOrder>(
      `/api/v1/orders/${orderId}/receive`,
      {
        method: "POST",
      },
      token
    ),

  getDashboard: (token: string) =>
    request<DashboardStats>("/api/v1/analytics/dashboard", {}, token),

  getRecommendations: (token: string) =>
    request<RecommendationsResponse>("/api/v1/analytics/recommendations", {}, token),

  listActivityLogs: (token: string, page = 1, pageSize = 20) =>
    request<PaginatedResponse<ActivityLog>>(
      `/api/v1/analytics/activity-logs?page=${page}&page_size=${pageSize}`,
      {},
      token
    ),

  getAiStatus: (token: string) =>
    request<AiStatusResponse>("/api/v1/ai/status", {}, token),

  syncAiKnowledge: (token: string) =>
    request<RagSyncResponse>(
      "/api/v1/ai/sync",
      {
        method: "POST",
      },
      token
    ),

  askCopilot: (token: string, question: string, topK = 6) =>
    request<CopilotAskResponse>(
      "/api/v1/ai/ask",
      {
        method: "POST",
        body: JSON.stringify({ question, top_k: topK, auto_sync: true }),
      },
      token
    ),
};
