import { createRouter, createWebHistory } from "vue-router";
import { useAuth } from "@/stores/auth";
import api from "@/api";
import { setPageMeta } from "@/seo";

// Layouts
import StoreLayout from "@/layouts/StoreLayout.vue";
import AdminLayout from "@/layouts/AdminLayout.vue";

const routes = [
  // ---------------- Customer-facing store ----------------
  {
    path: "/",
    component: StoreLayout,
    children: [
      { path: "", name: "landing", component: () => import("@/views/store/Landing.vue") },
      { path: "products", name: "store-products", meta: { title: "Shop all products", description: "Browse skincare, supplements and wellness products at Arman Wellness Enterprise. Order online with free in-store pickup or delivery." }, component: () => import("@/views/store/Products.vue") },
      { path: "category/:id", name: "category", meta: { title: "Shop by category" }, component: () => import("@/views/store/Products.vue") },
      { path: "product/:id", name: "product", component: () => import("@/views/store/ProductDetail.vue") },
      { path: "assistant", name: "assistant", meta: { title: "AI Shopping Assistant", description: "Chat with Arman Wellness' AI assistant to find the right skincare, supplements and wellness products for your needs." }, component: () => import("@/views/store/Assistant.vue") },
      { path: "cart", name: "cart", meta: { title: "Your cart" }, component: () => import("@/views/store/Cart.vue") },
      { path: "checkout", name: "checkout", meta: { title: "Checkout" }, component: () => import("@/views/store/Checkout.vue") },
      { path: "order-success/:number", name: "order-success", meta: { title: "Order placed" }, component: () => import("@/views/store/OrderSuccess.vue") },
    ],
  },

  // ---------------- Admin login (no layout) ----------------
  { path: "/admin/login", name: "admin-login", component: () => import("@/views/admin/Login.vue") },

  // ---------------- Admin portal (protected) ----------------
  {
    path: "/admin",
    component: AdminLayout,
    meta: { requiresAuth: true },
    children: [
      { path: "", redirect: { name: "dashboard" } },
      { path: "dashboard", name: "dashboard", component: () => import("@/views/admin/Dashboard.vue") },
      { path: "products", name: "admin-products", component: () => import("@/views/admin/Products.vue") },
      { path: "products/new", name: "product-new", component: () => import("@/views/admin/ProductForm.vue") },
      { path: "products/:id/edit", name: "product-edit", component: () => import("@/views/admin/ProductForm.vue") },
      { path: "products/:id", name: "admin-product", component: () => import("@/views/admin/ProductDetail.vue") },
      { path: "categories", name: "categories", component: () => import("@/views/admin/Categories.vue") },
      { path: "stock", name: "stock", component: () => import("@/views/admin/Stock.vue") },
      { path: "orders", name: "orders", component: () => import("@/views/admin/Orders.vue") },
      { path: "sales/new", name: "record-sale", component: () => import("@/views/admin/RecordSale.vue") },
      { path: "orders/:id", name: "order-detail", component: () => import("@/views/admin/OrderDetail.vue") },
      { path: "orders/:id/receipt", name: "receipt", component: () => import("@/views/admin/Receipt.vue") },
      { path: "customers", name: "customers", component: () => import("@/views/admin/Customers.vue") },
      { path: "customers/:id", name: "customer-detail", component: () => import("@/views/admin/CustomerDetail.vue") },
      { path: "suppliers", name: "suppliers", component: () => import("@/views/admin/Suppliers.vue") },
      { path: "visitors", name: "visitors", component: () => import("@/views/admin/Visitors.vue") },
      { path: "account", name: "account", component: () => import("@/views/admin/Account.vue") },
    ],
  },

  { path: "/:pathMatch(.*)*", redirect: "/" },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
});

router.beforeEach((to) => {
  const auth = useAuth();
  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { name: "admin-login", query: { next: to.fullPath } };
  }
  if (to.name === "admin-login" && auth.isAuthenticated) {
    return { name: "dashboard" };
  }
});

// Anonymous page-view tracking for the customer-facing store (never the admin).
function visitorId() {
  let v = localStorage.getItem("visitor_id");
  if (!v) {
    v =
      (crypto.randomUUID && crypto.randomUUID()) ||
      Date.now().toString(36) + Math.random().toString(36).slice(2);
    localStorage.setItem("visitor_id", v);
  }
  return v;
}

router.afterEach((to) => {
  // SEO: set title/description per route. Admin pages get a generic admin title;
  // the product page overrides this with product-specific meta after it loads.
  if (to.path.startsWith("/admin")) {
    document.title = "Admin · Arman Wellness Enterprise";
  } else {
    setPageMeta({
      title: to.meta?.title,
      description: to.meta?.description,
      path: to.fullPath,
    });
  }

  if (to.path.startsWith("/admin")) return;
  api.post("/track/", { path: to.fullPath, visitor_id: visitorId() }).catch(() => {});
});

export default router;
