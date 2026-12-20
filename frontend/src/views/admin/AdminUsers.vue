<script setup>
import { computed, onMounted, ref } from "vue";
import api from "../../services/api";
import toast from "../../store/toast";

const users = ref([]);
const searchQuery = ref("");
const statusFilter = ref("all");
const loading = ref(false);
const errorMessage = ref("");
const successMessage = ref("");

const activeUsersCount = computed(
  () => users.value.filter((u) => !u.is_blacklisted).length
);
const totalActiveBookings = computed(() =>
  users.value.reduce((sum, u) => sum + (u.active_bookings_count || 0), 0)
);

const filteredUsers = computed(() => {
  if (statusFilter.value === "active") {
    return users.value.filter((u) => !u.is_blacklisted);
  }
  if (statusFilter.value === "blacklisted") {
    return users.value.filter((u) => u.is_blacklisted);
  }
  return users.value;
});

function initials(name) {
  const parts = (name || "U").trim().split(/\s+/);
  return parts.length >= 2
    ? `${parts[0][0]}${parts[1][0]}`.toUpperCase()
    : (name || "TR").slice(0, 2).toUpperCase();
}

function formatDate(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString();
}

async function fetchUsers() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const qs = searchQuery.value.trim()
      ? `?q=${encodeURIComponent(searchQuery.value.trim())}`
      : "";
    const data = await api.get(`/admin/users${qs}`);
    users.value = data.users || [];
  } catch (err) {
    errorMessage.value = err.message || "Failed to load trekkers.";
  } finally {
    loading.value = false;
  }
}

function resetSearch() {
  searchQuery.value = "";
  statusFilter.value = "all";
  fetchUsers();
}

async function toggleBlacklist(user) {
  errorMessage.value = "";
  successMessage.value = "";

  const promptMsg = user.is_blacklisted
    ? `Restore trekker "${user.full_name}"?`
    : `Blacklist "${user.full_name}"? All of their active Booked bookings will be cancelled and trek slots restored.`;

  if (!window.confirm(promptMsg)) {
    return;
  }

  try {
    const updated = await api.patch(`/admin/users/${user.id}/blacklist`, {});
    const idx = users.value.findIndex((u) => u.id === user.id);
    if (idx !== -1) {
      users.value[idx] = updated;
    }
    if (updated.is_blacklisted) {
      successMessage.value = `Blacklisted "${updated.full_name}". Cancelled ${updated.cancelled_bookings || 0} active booking(s).`;
    } else {
      successMessage.value = `Restored "${updated.full_name}" successfully.`;
    }
    toast.success(successMessage.value);
  } catch (err) {
    errorMessage.value = err.message || "Failed to update trekker status.";
    toast.error(errorMessage.value);
  }
}

onMounted(fetchUsers);
</script>

<template>
  <div>
    <div class="mb-4">
      <span class="so-eyebrow-sm">Admin Portal</span>
      <h1 class="so-page-title">Trekkers &amp; Users</h1>
      <p class="so-page-sub">
        Search registered trekkers, monitor active bookings, and manage account access
      </p>
    </div>

    <!-- KPI Row -->
    <div class="row g-3 mb-4">
      <div class="col-md-4">
        <div class="so-kpi-card so-kpi-accent-primary">
          <div class="d-flex justify-content-between align-items-start">
            <span class="so-kpi-label">Registered Trekkers</span>
            <span class="so-kpi-icon">
              <span class="material-symbols-outlined" style="font-size: 1.1rem">group</span>
            </span>
          </div>
          <div class="so-kpi-value">{{ users.length }}</div>
          <div class="so-kpi-sub">Total accounts in view</div>
        </div>
      </div>
      <div class="col-md-4">
        <div class="so-kpi-card so-kpi-accent-mint">
          <div class="d-flex justify-content-between align-items-start">
            <span class="so-kpi-label">Active Accounts</span>
            <span class="so-kpi-icon so-kpi-icon-mint">
              <span class="material-symbols-outlined" style="font-size: 1.1rem">verified_user</span>
            </span>
          </div>
          <div class="so-kpi-value">{{ activeUsersCount }}</div>
          <div class="so-kpi-sub">Cleared for trek booking</div>
        </div>
      </div>
      <div class="col-md-4">
        <div class="so-kpi-card so-kpi-accent-orange">
          <div class="d-flex justify-content-between align-items-start">
            <span class="so-kpi-label">Active Bookings</span>
            <span class="so-kpi-icon so-kpi-icon-orange">
              <span class="material-symbols-outlined" style="font-size: 1.1rem">hiking</span>
            </span>
          </div>
          <div class="so-kpi-value">{{ totalActiveBookings }}</div>
          <div class="so-kpi-sub">Across listed trekkers</div>
        </div>
      </div>
    </div>

    <div v-if="successMessage" class="alert alert-success py-2" role="alert">
      {{ successMessage }}
    </div>
    <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
      {{ errorMessage }}
    </div>

    <div class="d-flex flex-wrap align-items-center justify-content-between gap-3 mb-3">
      <div class="so-tab-bar" role="group" aria-label="Filter trekkers by account status">
        <button
          type="button"
          class="so-tab-pill"
          :class="{ 'is-active': statusFilter === 'all' }"
          @click="statusFilter = 'all'"
        >
          All ({{ users.length }})
        </button>
        <button
          type="button"
          class="so-tab-pill"
          :class="{ 'is-active': statusFilter === 'active' }"
          @click="statusFilter = 'active'"
        >
          Active ({{ activeUsersCount }})
        </button>
        <button
          type="button"
          class="so-tab-pill"
          :class="{ 'is-active': statusFilter === 'blacklisted' }"
          @click="statusFilter = 'blacklisted'"
        >
          Blacklisted ({{ users.length - activeUsersCount }})
        </button>
      </div>
    </div>

    <form class="so-filter-bar row g-2 align-items-end mb-4" @submit.prevent="fetchUsers">
      <div class="col-md-9">
        <label for="user-search" class="so-label">Search by User ID, Full Name, or Username</label>
        <div class="so-input-group-icon">
          <span class="material-symbols-outlined">search</span>
          <input
            id="user-search"
            v-model="searchQuery"
            type="search"
            class="so-input"
            placeholder="e.g. 3 or Rohan"
          />
        </div>
      </div>
      <div class="col-md-3 d-flex gap-2">
        <button type="submit" class="so-btn-primary flex-grow-1" :disabled="loading">
          Search
        </button>
        <button type="button" class="so-btn-outline" @click="resetSearch">
          Reset
        </button>
      </div>
    </form>

    <div class="so-card">
      <div tabindex="0" role="region" aria-label="Trekkers table" class="so-table-wrap">
        <table class="so-table">
          <thead>
            <tr>
              <th scope="col">ID</th>
              <th scope="col">Trekker</th>
              <th scope="col">Email &amp; Contact</th>
              <th scope="col">Bookings</th>
              <th scope="col">Joined</th>
              <th scope="col">Status</th>
              <th scope="col" class="text-end">Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading">
              <td colspan="7" class="text-center text-muted py-5">Loading trekkers...</td>
            </tr>
            <tr v-else-if="!filteredUsers.length">
              <td colspan="7" class="text-center text-muted py-5">No trekkers found.</td>
            </tr>
            <tr v-for="user in filteredUsers" :key="user.id">
              <th scope="row" class="text-muted fw-semibold">#{{ user.id }}</th>
              <td>
                <div class="d-flex align-items-center gap-2">
                  <span class="so-initials">{{ initials(user.full_name) }}</span>
                  <div>
                    <div class="fw-bold" style="color: #012d1d">{{ user.full_name }}</div>
                    <div class="text-muted small">@{{ user.username }}</div>
                  </div>
                </div>
              </td>
              <td class="small">
                <div>{{ user.email }}</div>
                <div class="text-muted">{{ user.contact || "No contact" }}</div>
              </td>
              <td class="small">
                <strong>{{ user.bookings_count }}</strong> total
                <span class="text-muted">({{ user.active_bookings_count }} active)</span>
              </td>
              <td class="small text-muted">{{ formatDate(user.created_at) }}</td>
              <td>
                <span
                  class="so-badge"
                  :class="user.is_blacklisted ? 'so-badge-red' : 'so-badge-mint'"
                >
                  &bull; {{ user.status_label }}
                </span>
              </td>
              <td class="text-end">
                <button
                  type="button"
                  :class="user.is_blacklisted ? 'so-btn-success-outline' : 'so-btn-danger'"
                  @click="toggleBlacklist(user)"
                >
                  {{ user.is_blacklisted ? "Restore" : "Blacklist" }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
