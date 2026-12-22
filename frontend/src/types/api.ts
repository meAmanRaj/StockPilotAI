export type UserRole = "admin" | "employee";

export type PurchaseOrderStatus =
  | "pending_approval"
  | "approved"
  | "rejected"
  | "received"
  | "cancelled";

export interface ApiErrorPayload {
  error: {
    code: string;
    message: string;
    details?: Record<string, unknown>;
  };
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface HealthResponse {
  status: string;
  database: string;
  app: string;
  version: string;
}

export interface WorkspaceResponse {
  id: number;
  name: string;
  slug: string;
  is_demo: boolean;
  created_at: string;
}

export interface UserResponse {
  id: number;
  workspace_id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: UserResponse;
  workspace?: WorkspaceResponse | null;
}

export interface Product {
  id: number;
  workspace_id: number;
  default_supplier_id: number | null;
  sku: string;
  name: string;
  description: string | null;
  category: string;
  quantity: number;
  unit_price: string;
  reorder_threshold: number;
  target_stock_level: number;
  is_low_stock: boolean;
  created_at: string;
  updated_at: string;
}

export interface ProductCreatePayload {
  sku: string;
  name: string;
  description?: string | null;
  category: string;
  quantity: number;
  unit_price: number | string;
  reorder_threshold: number;
  target_stock_level: number;
  default_supplier_id?: number | null;
}

export interface ProductUpdatePayload {
  sku?: string;
  name?: string;
  description?: string | null;
  category?: string;
  unit_price?: number | string;
  reorder_threshold?: number;
  target_stock_level?: number;
  default_supplier_id?: number | null;
}

export interface StockAdjustmentPayload {
  delta: number;
  reason: string;
}

export interface Supplier {
  id: number;
  workspace_id: number;
  name: string;
  contact_name: string | null;
  email: string | null;
  phone: string | null;
  address: string | null;
  lead_time_days: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface SupplierPayload {
  name: string;
  contact_name?: string | null;
  email?: string | null;
  phone?: string | null;
  address?: string | null;
  lead_time_days: number;
  is_active: boolean;
}

export interface PurchaseOrderItem {
  id: number;
  purchase_order_id: number;
  product_id: number;
  quantity_ordered: number;
  quantity_received: number;
  unit_cost: string;
  line_total: string;
}

export interface PurchaseOrder {
  id: number;
  workspace_id: number;
  supplier_id: number;
  order_number: string;
  status: PurchaseOrderStatus;
  notes: string | null;
  total_amount: string;
  requested_by_id: number;
  approved_by_id: number | null;
  approved_at: string | null;
  received_by_id: number | null;
  received_at: string | null;
  created_at: string;
  updated_at: string;
  items: PurchaseOrderItem[];
}

export interface PurchaseOrderCreatePayload {
  supplier_id: number;
  notes?: string | null;
  items: Array<{
    product_id: number;
    quantity_ordered: number;
    unit_cost?: number | string | null;
  }>;
}

export interface ReplenishmentRecommendation {
  product_id: number;
  sku: string;
  product_name: string;
  category: string;
  current_quantity: number;
  reorder_threshold: number;
  target_stock_level: number;
  recommended_order_quantity: number;
  estimated_cost: string;
  urgency: "critical" | "high" | "medium";
  suggested_supplier_id: number | null;
  suggested_supplier_name: string | null;
  auto_ordered: boolean;
}

export interface RecommendationsResponse {
  advisory_notice: string;
  total_recommendations: number;
  total_estimated_cost: string;
  recommendations: ReplenishmentRecommendation[];
}

export interface CategoryBreakdownItem {
  category: string;
  product_count: number;
  total_units: number;
  total_value: string;
}

export interface DashboardStats {
  total_products: number;
  total_inventory_units: number;
  total_inventory_value: string;
  low_stock_count: number;
  out_of_stock_count: number;
  total_suppliers: number;
  pending_orders_count: number;
  approved_orders_count: number;
  received_orders_count: number;
  received_orders_spend: string;
  category_breakdown: CategoryBreakdownItem[];
}

export interface ActivityLog {
  id: number;
  workspace_id: number;
  user_id: number | null;
  action: string;
  entity_type: string;
  entity_id: number | null;
  summary: string;
  details: Record<string, unknown> | null;
  created_at: string;
}

export interface DemoSeedResponse {
  workspace_id: number;
  workspace_name: string;
  workspace_slug: string;
  admin_email: string;
  employee_email: string;
  demo_password: string;
  suppliers_created: number;
  products_created: number;
  purchase_orders_created: number;
  activity_logs_created: number;
  already_seeded: boolean;
}

export interface RagSourceItem {
  source_type: string;
  source_id: number;
  title: string;
  similarity_score: number;
}

export interface CopilotAskResponse {
  answer: string;
  model: string;
  embedding_model: string;
  synced_documents: number;
  sources: RagSourceItem[];
}

export interface RagSyncResponse {
  workspace_id: number;
  total_documents: number;
  newly_embedded: number;
  unchanged: number;
  embedding_model: string;
}

export interface AiStatusResponse {
  gemini_configured: boolean;
  chat_model: string;
  embedding_model: string;
  indexed_documents: number;
}
