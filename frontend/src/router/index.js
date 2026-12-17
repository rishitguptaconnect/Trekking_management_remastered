import { createRouter, createWebHistory } from "vue-router";
import { setUnauthorizedHandler } from "../services/api";
import auth, { getDashboardPath } from "../store/auth";

import LandingView from "../views/LandingView.vue";
import LoginView from "../views/LoginView.vue";
import RegisterView from "../views/RegisterView.vue";
import AdminTreks from "../views/admin/AdminTreks.vue";
import AdminStaff from "../views/admin/AdminStaff.vue";
import AdminUsers from "../views/admin/AdminUsers.vue";
import AdminBookings from "../views/admin/AdminBookings.vue";
import StaffDashboard from "../views/staff/StaffDashboard.vue";
import StaffTrekManage from "../views/staff/StaffTrekManage.vue";
import UserDashboard from "../views/user/UserDashboard.vue";
import UserTreks from "../views/user/UserTreks.vue";
import UserBookings from "../views/user/UserBookings.vue";
import UserProfile from "../views/user/UserProfile.vue";

const routes = [
  {
    path: "/",
    name: "landing",
    component: LandingView,
  },
  {
    path: "/login",
    name: "login",
    component: LoginView,
    meta: { guestOnly: true },
  },
  {
    path: "/register",
    name: "register",
    component: RegisterView,
    meta: { guestOnly: true },
  },
  {
    path: "/admin/dashboard",
    name: "admin-dashboard",
    component: () => import("../views/admin/AdminDashboard.vue"),
    meta: { requiresAuth: true, roles: ["admin"] },
  },
  {
    path: "/admin/treks",
    name: "admin-treks",
    component: AdminTreks,
    meta: { requiresAuth: true, roles: ["admin"] },
  },
  {
    path: "/admin/staff",
    name: "admin-staff",
    component: AdminStaff,
    meta: { requiresAuth: true, roles: ["admin"] },
  },
  {
    path: "/admin/users",
    name: "admin-users",
    component: AdminUsers,
    meta: { requiresAuth: true, roles: ["admin"] },
  },
  {
    path: "/admin/bookings",
    name: "admin-bookings",
    component: AdminBookings,
    meta: { requiresAuth: true, roles: ["admin"] },
  },
  {
    path: "/staff/dashboard",
    name: "staff-dashboard",
    component: StaffDashboard,
    meta: { requiresAuth: true, roles: ["staff"] },
  },
  {
    path: "/staff/treks/:id",
    name: "staff-trek-manage",
    component: StaffTrekManage,
    meta: { requiresAuth: true, roles: ["staff"] },
  },
  {
    path: "/user/dashboard",
    name: "user-dashboard",
    component: UserDashboard,
    meta: { requiresAuth: true, roles: ["user"] },
  },
  {
    path: "/user/treks",
    name: "user-treks",
    component: UserTreks,
    meta: { requiresAuth: true, roles: ["user"] },
  },
  {
    path: "/user/bookings",
    name: "user-bookings",
    component: UserBookings,
    meta: { requiresAuth: true, roles: ["user"] },
  },
  {
    path: "/user/profile",
    name: "user-profile",
    component: UserProfile,
    meta: { requiresAuth: true, roles: ["user"] },
  },
  {
    path: "/:pathMatch(.*)*",
    redirect: "/",
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

setUnauthorizedHandler(() => {
  auth.clearSession();
  if (router.currentRoute.value.path !== "/login") {
    router.push("/login");
  }
});

router.beforeEach(async (to) => {
  if (!auth.hydrated) {
    await auth.hydrate();
  }

  if (to.meta.guestOnly && auth.isAuthenticated) {
    return getDashboardPath(auth.role);
  }

  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return "/login";
  }

  if (to.meta.roles && !to.meta.roles.includes(auth.role)) {
    return getDashboardPath(auth.role);
  }

  return true;
});

export default router;
