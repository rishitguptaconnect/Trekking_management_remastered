<script setup>
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { usePwaInstall } from "../composables/usePwaInstall";
import auth, { getDashboardPath } from "../store/auth";
import toast from "../store/toast";

const route = useRoute();
const router = useRouter();
const sidebarOpen = ref(false);
const { canInstall, installing, handleInstallClick } = usePwaInstall();

watch(
  () => route.fullPath,
  () => {
    sidebarOpen.value = false;
  }
);

const isDarkSidebar = computed(() => auth.role === "admin" || auth.role === "staff");

const portalLabel = computed(() => {
  if (auth.role === "admin") return "ADMIN PORTAL";
  if (auth.role === "staff") return "STAFF PORTAL";
  return "TREKKER PORTAL";
});

const navItems = computed(() => {
  if (auth.role === "admin") {
    return [
      { to: "/admin/dashboard", label: "Dashboard", icon: "grid_view" },
      { to: "/admin/treks", label: "Treks & Routes", icon: "terrain" },
      { to: "/admin/staff", label: "Field Staff", icon: "badge" },
      { to: "/admin/users", label: "Trekkers", icon: "group" },
      { to: "/admin/bookings", label: "Bookings", icon: "receipt_long" },
    ];
  }
  if (auth.role === "staff") {
    return [
      { to: "/staff/dashboard", label: "Assigned Treks", icon: "route" },
    ];
  }
  return [
    { to: "/user/dashboard", label: "Dashboard", icon: "grid_view" },
    { to: "/user/treks", label: "Explore Treks", icon: "explore" },
    { to: "/user/bookings", label: "My Bookings", icon: "luggage" },
    { to: "/user/profile", label: "Profile & Security", icon: "person" },
  ];
});

const pageTitle = computed(() => {
  const map = {
    "admin-dashboard": "Operations & Dispatch",
    "admin-treks": "Treks & Expeditions",
    "admin-staff": "Field Staff & Guides",
    "admin-users": "Trekkers & Users",
    "admin-bookings": "Bookings History",
    "staff-dashboard": "Assigned Treks",
    "staff-trek-manage": "Trek Operations",
    "user-dashboard": "Dashboard",
    "user-treks": "Explore Treks",
    "user-bookings": "My Bookings",
    "user-profile": "Profile & Security",
  };
  return map[route.name] || "Console";
});

const userInitials = computed(() => {
  const name = (auth.user?.full_name || auth.user?.username || "U").trim();
  const parts = name.split(/\s+/);
  return parts.length >= 2
    ? `${parts[0][0]}${parts[1][0]}`.toUpperCase()
    : name.slice(0, 2).toUpperCase();
});

const statusBadgeText = computed(() => {
  if (auth.role === "admin") return "";
  if (auth.role === "staff") return "Sat-Link: Online";
  return "";
});

function isActiveRoute(itemPath) {
  if (itemPath === "/staff/dashboard" && route.name === "staff-trek-manage") {
    return true;
  }
  return route.path === itemPath;
}

async function handleLogout() {
  await auth.logout();
  sidebarOpen.value = false;
  toast.info("Signed out successfully.");
  router.push("/login");
}
</script>

<template>
  <div class="so-shell">
    <div
      v-if="sidebarOpen"
      class="so-sidebar-backdrop d-lg-none"
      @click="sidebarOpen = false"
    ></div>

    <aside
      class="so-sidebar"
      :class="[
        isDarkSidebar ? 'so-sidebar-dark' : 'so-sidebar-light',
        { 'is-open': sidebarOpen },
      ]"
      aria-label="Portal navigation"
    >
      <!-- Brand -->
      <RouterLink
        :to="getDashboardPath(auth.role)"
        class="d-flex align-items-center gap-2 text-decoration-none px-2 mb-4"
      >
        <img
          src="/icons/icon.svg"
          alt=""
          width="34"
          height="34"
          class="rounded-2 flex-shrink-0"
        />
        <span class="d-flex flex-column">
          <span
            class="so-brand-wordmark"
            :style="{ color: isDarkSidebar ? '#ffffff' : '#012d1d' }"
          >
            SummitOps
          </span>
          <span
            class="so-brand-sub"
            :style="{ color: isDarkSidebar ? '#a5d0b9' : '#414844' }"
          >
            {{ portalLabel }}
          </span>
        </span>
      </RouterLink>

      <!-- Navigation -->
      <div
        class="so-nav-group-label px-2 mb-2"
        :style="{ color: isDarkSidebar ? '#86af99' : '#717973' }"
      >
        {{ auth.role === "admin" ? "Command Center" : auth.role === "staff" ? "Field Operations" : "Expedition Hub" }}
      </div>

      <nav class="d-flex flex-column gap-1 flex-grow-1">
        <RouterLink
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="so-side-link"
          :class="[
            isDarkSidebar ? 'so-side-dark' : 'so-side-light',
            { 'is-active': isActiveRoute(item.to) },
          ]"
        >
          <span class="material-symbols-outlined so-side-icon" aria-hidden="true">
            {{ item.icon }}
          </span>
          <span>{{ item.label }}</span>
        </RouterLink>
      </nav>

      <!-- Install PWA Button -->
      <button
        v-if="canInstall"
        type="button"
        class="so-install-side mb-2"
        :class="isDarkSidebar ? 'is-dark' : 'is-light'"
        :disabled="installing"
        @click="handleInstallClick"
      >
        <span class="material-symbols-outlined" style="font-size: 1.05rem">download</span>
        <span>Install App</span>
      </button>

      <!-- User Profile Footer -->
      <div
        class="so-side-profile"
        :class="isDarkSidebar ? 'is-dark' : 'is-light'"
      >
        <span
          class="so-initials"
          :style="
            isDarkSidebar
              ? 'background: #1b4332; color: #c1ecd4'
              : 'background: #012d1d; color: #ffffff'
          "
        >
          {{ userInitials }}
        </span>
        <div class="flex-grow-1 overflow-hidden">
          <div
            class="text-truncate fw-bold"
            style="font-size: 0.8rem"
            :style="{ color: isDarkSidebar ? '#ffffff' : '#0b1c30' }"
          >
            {{ auth.user?.full_name || auth.user?.username }}
          </div>
          <div
            class="text-uppercase"
            style="font-size: 0.62rem; font-weight: 700; letter-spacing: 0.05em"
            :style="{ color: isDarkSidebar ? '#a5d0b9' : '#414844' }"
          >
            {{ auth.role }}
          </div>
        </div>
        <button
          type="button"
          class="so-logout-btn"
          :class="isDarkSidebar ? 'is-dark' : 'is-light'"
          title="Logout"
          aria-label="Logout"
          @click="handleLogout"
        >
          <span class="material-symbols-outlined" style="font-size: 1.15rem">logout</span>
        </button>
      </div>
    </aside>

    <!-- Main Area -->
    <div class="so-shell-main">
      <header class="so-topbar">
        <div class="d-flex align-items-center gap-2 min-width-0">
          <button
            type="button"
            class="so-menu-btn d-lg-none"
            aria-label="Toggle sidebar"
            @click="sidebarOpen = !sidebarOpen"
          >
            <span class="material-symbols-outlined">menu</span>
          </button>

          <div class="d-flex align-items-center gap-2 text-truncate">
            <span class="so-crumb-root d-none d-sm-inline">{{ portalLabel }}</span>
            <span class="so-crumb-sep d-none d-sm-inline">/</span>
            <span class="so-crumb-page text-truncate">{{ pageTitle }}</span>
          </div>
        </div>

        <div class="d-flex align-items-center gap-3 flex-shrink-0">
          <span v-if="statusBadgeText" class="so-live-pill d-none d-md-inline-flex">
            <span class="so-live-dot"></span>
            {{ statusBadgeText }}
          </span>
          <span v-else class="so-live-pill-spacer d-none d-md-inline-flex" aria-hidden="true">&nbsp;</span>
          <div class="d-none d-sm-flex align-items-center gap-2">
            <span class="so-initials" style="width: 1.95rem; height: 1.95rem; font-size: 0.68rem">
              {{ userInitials }}
            </span>
            <span class="fw-semibold" style="font-size: 0.82rem; color: #0b1c30">
              {{ auth.user?.full_name }}
            </span>
          </div>
        </div>
      </header>

      <main class="so-shell-content">
        <slot />
      </main>
    </div>
  </div>
</template>

<style scoped>
.so-nav-group-label {
  font-size: 0.62rem;
  font-weight: 700;
  letter-spacing: 0.09em;
  text-transform: uppercase;
}

.so-side-link {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  padding: 0.62rem 0.8rem;
  border-radius: 0.5rem;
  font-size: 0.84rem;
  font-weight: 600;
  text-decoration: none;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.so-side-icon {
  font-size: 1.18rem;
}

.so-side-dark {
  color: rgba(193, 236, 212, 0.78);
}

.so-side-dark:hover {
  background: rgba(255, 255, 255, 0.08);
  color: #ffffff;
}

.so-side-dark.is-active {
  background: #1b4332;
  color: #ffffff;
  box-shadow: inset 3px 0 0 #fd6c1a;
}

.so-side-light {
  color: #414844;
}

.so-side-light:hover {
  background: #eff4ff;
  color: #012d1d;
}

.so-side-light.is-active {
  background: #012d1d;
  color: #ffffff;
}

.so-install-side {
  width: 100%;
  border-radius: 0.5rem;
  padding: 0.5rem 0.75rem;
  font-size: 0.78rem;
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.4rem;
  cursor: pointer;
}

.so-install-side.is-dark {
  background: rgba(193, 236, 212, 0.12);
  border: 1px solid rgba(193, 236, 212, 0.28);
  color: #c1ecd4;
}

.so-install-side.is-light {
  background: #eff4ff;
  border: 1px solid #dce9ff;
  color: #012d1d;
}

.so-side-profile {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  padding: 0.7rem;
  border-radius: 0.6rem;
  margin-top: 0.5rem;
}

.so-side-profile.is-dark {
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(193, 236, 212, 0.14);
}

.so-side-profile.is-light {
  background: #eff4ff;
  border: 1px solid #dce9ff;
}

.so-logout-btn {
  border: 0;
  background: transparent;
  padding: 0.35rem;
  border-radius: 0.4rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.so-logout-btn.is-dark {
  color: #a5d0b9;
}

.so-logout-btn.is-dark:hover {
  background: rgba(255, 255, 255, 0.12);
  color: #ffffff;
}

.so-logout-btn.is-light {
  color: #414844;
}

.so-logout-btn.is-light:hover {
  background: #dce9ff;
  color: #ba1a1a;
}

.so-menu-btn {
  border: 1px solid #dce9ff;
  background: #f8f9ff;
  color: #012d1d;
  border-radius: 0.45rem;
  padding: 0.35rem 0.45rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.so-crumb-root {
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.07em;
  color: #717973;
}

.so-crumb-sep {
  color: #c1c8c2;
}

.so-crumb-page {
  font-family: var(--so-font-display);
  font-size: 0.92rem;
  font-weight: 700;
  color: #012d1d;
}

.so-live-pill-spacer {
  min-width: 9.5rem;
  height: 1.75rem;
}
</style>
