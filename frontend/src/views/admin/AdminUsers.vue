<script setup>
import { onMounted, ref } from "vue";
import api from "../../services/api";
import toast from "../../store/toast";

const users = ref([]);
const searchQuery = ref("");
const loading = ref(false);
const errorMessage = ref("");
const successMessage = ref("");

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
      <h1 class="h3 mb-0">Trekker Management</h1>
      <p class="text-muted small mb-0">
        Search registered trekkers and manage account access
      </p>
    </div>

    <div v-if="successMessage" class="alert alert-success py-2" role="alert">
      {{ successMessage }}
    </div>
    <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
      {{ errorMessage }}
    </div>

    <form class="card shadow-sm border-0 mb-4" @submit.prevent="fetchUsers">
      <div class="card-body row g-2 align-items-end">
        <div class="col-md-9">
          <label for="user-search" class="form-label small mb-1">
            Search by User ID, Full Name, or Username
          </label>
          <input
            id="user-search"
            v-model="searchQuery"
            type="search"
            class="form-control"
            placeholder="e.g. 3 or Rohan"
          />
        </div>
        <div class="col-md-3 d-flex gap-2">
          <button type="submit" class="btn btn-dark flex-grow-1" :disabled="loading">
            Search
          </button>
          <button
            type="button"
            class="btn btn-outline-secondary"
            @click="resetSearch"
          >
            Reset
          </button>
        </div>
      </div>
    </form>

    <div class="card shadow-sm border-0">
      <div
        tabindex="0"
        role="region"
        aria-label="Trekkers table"
        class="table-responsive table-region"
      >
        <table class="table table-hover align-middle mb-0">
          <thead class="table-light">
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
              <td colspan="7" class="text-center text-muted py-4">
                Loading trekkers...
              </td>
            </tr>
            <tr v-else-if="!users.length">
              <td colspan="7" class="text-center text-muted py-4">
                No trekkers found.
              </td>
            </tr>
            <tr v-for="user in users" :key="user.id">
              <th scope="row">#{{ user.id }}</th>
              <td>
                <div class="fw-semibold">{{ user.full_name }}</div>
                <div class="text-muted small">@{{ user.username }}</div>
              </td>
              <td class="small">
                <div>{{ user.email }}</div>
                <div class="text-muted">{{ user.contact || "No contact" }}</div>
              </td>
              <td class="small">
                <strong>{{ user.bookings_count }}</strong> total
                <span class="text-muted">
                  ({{ user.active_bookings_count }} active)
                </span>
              </td>
              <td class="small text-muted">{{ formatDate(user.created_at) }}</td>
              <td>
                <span
                  class="badge"
                  :class="user.is_blacklisted ? 'bg-danger' : 'bg-success'"
                >
                  {{ user.status_label }}
                </span>
              </td>
              <td class="text-end">
                <button
                  type="button"
                  class="btn btn-sm"
                  :class="
                    user.is_blacklisted
                      ? 'btn-outline-success'
                      : 'btn-outline-danger'
                  "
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
