<script setup>
import { computed, onMounted, onUnmounted, ref } from "vue";
import api from "../../services/api";
import toast from "../../store/toast";

const TABS = [
  { label: "All", value: "" },
  { label: "Booked", value: "Booked" },
  { label: "Cancelled", value: "Cancelled" },
  { label: "Completed", value: "Completed" },
];

const selectedStatus = ref("");
const bookings = ref([]);
const loading = ref(false);
const cancellingId = ref(null);
const errorMessage = ref("");
const successMessage = ref("");
const tabButtons = ref([]);

const exporting = ref(false);
const exportBanner = ref(null);
const liveAnnouncement = ref("");
let pollTimer = null;

const activeTabId = computed(() => tabId(selectedStatus.value));

function stopPolling() {
  if (pollTimer !== null) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
}

function tabId(value) {
  return `booking-tab-${value || "all"}`;
}

function localTodayIso() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function trekBadgeClass(status) {
  const map = {
    Pending: "so-badge-orange",
    Approved: "so-badge-blue",
    Open: "so-badge-mint",
    Closed: "so-badge-slate",
    Ongoing: "so-badge-blue",
    Completed: "so-badge-dark",
  };
  return map[status] || "so-badge-slate";
}

function bookingBadgeClass(status) {
  if (status === "Booked") return "so-badge-mint";
  if (status === "Cancelled") return "so-badge-red";
  if (status === "Completed") return "so-badge-dark";
  return "so-badge-slate";
}

function difficultyBadgeClass(diff) {
  if (diff === "Easy") return "so-badge-mint";
  if (diff === "Moderate") return "so-badge-orange";
  if (diff === "Hard") return "so-badge-red";
  return "so-badge-slate";
}

function formatDateTime(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString();
}

function canCancel(booking) {
  if (booking.status !== "Booked") return false;
  const trekStatus = booking.trek_status || booking.trek?.status;
  if (trekStatus === "Ongoing" || trekStatus === "Completed") return false;
  const startDate = booking.start_date || booking.trek?.start_date;
  if (!startDate) return false;
  return startDate >= localTodayIso();
}

async function fetchBookings() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const qs = selectedStatus.value
      ? `?status=${encodeURIComponent(selectedStatus.value)}`
      : "";
    const data = await api.get(`/user/bookings${qs}`);
    bookings.value = data.bookings || [];
  } catch (err) {
    errorMessage.value = err.message || "Failed to load booking history.";
  } finally {
    loading.value = false;
  }
}

function selectTab(value, index = null) {
  if (selectedStatus.value !== value) {
    selectedStatus.value = value;
    successMessage.value = "";
    fetchBookings();
  }
  if (index !== null && tabButtons.value[index]) {
    const btn = tabButtons.value[index];
    btn.focus();
    btn.scrollIntoView({ block: "nearest", inline: "nearest" });
  }
}

function handleTabKeydown(event, currentIndex) {
  const count = TABS.length;
  let nextIndex = null;

  if (event.key === "ArrowRight") {
    nextIndex = (currentIndex + 1) % count;
  } else if (event.key === "ArrowLeft") {
    nextIndex = (currentIndex - 1 + count) % count;
  } else if (event.key === "Home") {
    nextIndex = 0;
  } else if (event.key === "End") {
    nextIndex = count - 1;
  }

  if (nextIndex !== null) {
    event.preventDefault();
    selectTab(TABS[nextIndex].value, nextIndex);
  }
}

async function handleCancel(booking) {
  errorMessage.value = "";
  successMessage.value = "";

  const name = booking.trek_name || booking.trek?.name || `Trek #${booking.trek_id}`;
  if (!window.confirm(`Cancel your booking (#${booking.id}) for "${name}"?`)) {
    return;
  }

  cancellingId.value = booking.id;
  try {
    await api.patch(`/user/bookings/${booking.id}/cancel`, {});
    successMessage.value = `Booking #${booking.id} for "${name}" has been cancelled.`;
    toast.success(successMessage.value);
    await fetchBookings();
  } catch (err) {
    errorMessage.value = err.message || "Unable to cancel booking.";
    toast.error(errorMessage.value);
  } finally {
    cancellingId.value = null;
  }
}

async function triggerCsvDownload(downloadUrl, filename) {
  try {
    await api.download(downloadUrl, filename || "bookings_export.csv");
  } catch (err) {
    errorMessage.value = err.message || "Failed to download exported CSV.";
  }
}

async function handleExportCsv() {
  errorMessage.value = "";
  exportBanner.value = null;
  stopPolling();
  exporting.value = true;

  try {
    const queued = await api.post("/user/bookings/export", {});
    const taskId = queued.task_id;
    liveAnnouncement.value = "Generating your CSV booking export in the background.";
    toast.info("Generating your booking CSV export...");

    pollTimer = setInterval(async () => {
      try {
        const statusRes = await api.get(`/user/bookings/export/${taskId}`);
        if (statusRes.state === "SUCCESS") {
          stopPolling();
          exporting.value = false;
          exportBanner.value = {
            filename: statusRes.filename,
            downloadUrl: statusRes.download_url,
          };
          liveAnnouncement.value =
            "Your booking history CSV export is ready. Download started. Actions available.";
          toast.success(`CSV export ready (${statusRes.filename})!`);
          await triggerCsvDownload(statusRes.download_url, statusRes.filename);
        } else if (statusRes.state === "FAILURE") {
          stopPolling();
          exporting.value = false;
          errorMessage.value =
            statusRes.message || "CSV export job failed on the worker.";
          liveAnnouncement.value = "CSV export failed.";
          toast.error(errorMessage.value);
        }
      } catch (pollErr) {
        stopPolling();
        exporting.value = false;
        errorMessage.value =
          pollErr.message || "Lost connection while polling export status.";
        toast.error(errorMessage.value);
      }
    }, 1500);
  } catch (err) {
    exporting.value = false;
    errorMessage.value = err.message || "Unable to start CSV export.";
    toast.error(errorMessage.value);
  }
}

onMounted(fetchBookings);
onUnmounted(stopPolling);
</script>

<template>
  <div>
    <p v-if="liveAnnouncement" class="visually-hidden">Export status notification</p>
    <div class="visually-hidden" aria-live="polite">{{ liveAnnouncement }}</div>

    <!-- Header -->
    <div class="d-flex flex-wrap justify-content-between align-items-end gap-3 mb-4">
      <div>
        <span class="so-eyebrow-sm">Trekker Portal</span>
        <h1 class="so-page-title">My Bookings &amp; Permits</h1>
        <p class="so-page-sub">
          Track trek lifecycles, export booking history via Celery CSV, and manage cancellations
        </p>
      </div>

      <div class="d-flex flex-wrap align-items-center gap-2">
        <button
          type="button"
          class="so-btn-outline"
          :disabled="exporting"
          @click="handleExportCsv"
        >
          <span
            v-if="exporting"
            class="spinner-border spinner-border-sm"
            aria-hidden="true"
          ></span>
          <span v-else class="material-symbols-outlined" style="font-size: 1.05rem">download</span>
          {{ exporting ? "Exporting CSV..." : "Export History (CSV)" }}
        </button>
        <button type="button" class="so-btn-outline" :disabled="loading" @click="fetchBookings">
          {{ loading ? "Refreshing..." : "Refresh" }}
        </button>
        <RouterLink to="/user/treks" class="so-btn-primary">
          <span class="material-symbols-outlined" style="font-size: 1.05rem">add</span>
          Book New Expedition
        </RouterLink>
      </div>
    </div>

    <div
      v-if="exportBanner"
      role="region"
      aria-label="Export notification"
      class="alert alert-info alert-dismissible d-flex flex-wrap justify-content-between align-items-center gap-2 py-2"
    >
      <div>
        <strong>CSV Ready:</strong> Your booking export
        (<code>{{ exportBanner.filename }}</code>) has been prepared and downloaded.
      </div>
      <div class="d-flex align-items-center gap-2">
        <button
          type="button"
          class="so-btn-outline"
          @click="triggerCsvDownload(exportBanner.downloadUrl, exportBanner.filename)"
        >
          Download Again
        </button>
        <button
          type="button"
          class="btn-close position-static"
          aria-label="Dismiss notification"
          @click="exportBanner = null"
        ></button>
      </div>
    </div>

    <div v-if="successMessage" class="alert alert-success py-2" role="status">
      {{ successMessage }}
    </div>
    <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
      {{ errorMessage }}
    </div>

    <!-- Accessible Status Tabs -->
    <div class="mb-3">
      <div
        role="tablist"
        aria-label="Filter bookings by status"
        class="so-tab-bar"
      >
        <button
          v-for="(tab, idx) in TABS"
          :id="tabId(tab.value)"
          :key="tab.label"
          ref="tabButtons"
          type="button"
          role="tab"
          class="so-tab-pill"
          :class="{ 'is-active': selectedStatus === tab.value }"
          :aria-selected="selectedStatus === tab.value"
          :tabindex="selectedStatus === tab.value ? 0 : -1"
          @click="selectTab(tab.value, idx)"
          @keydown="handleTabKeydown($event, idx)"
        >
          {{ tab.label }}
        </button>
      </div>
    </div>

    <div role="tabpanel" :aria-labelledby="activeTabId">
      <div class="so-card">
        <div tabindex="0" role="region" aria-label="Trekker booking history" class="so-table-wrap">
          <table class="so-table">
            <thead>
              <tr>
                <th scope="col">ID</th>
                <th scope="col">Trek &amp; Location</th>
                <th scope="col">Trek Dates</th>
                <th scope="col">Trek Lifecycle</th>
                <th scope="col">Booking Status</th>
                <th scope="col">Booked / Cancelled</th>
                <th scope="col" class="text-end">Action</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="loading">
                <td colspan="7" class="text-center text-muted py-5">Loading booking records...</td>
              </tr>
              <tr v-else-if="!bookings.length">
                <td colspan="7" class="text-center text-muted py-5">
                  No bookings found for this filter.
                </td>
              </tr>
              <tr v-for="booking in bookings" :key="booking.id">
                <th scope="row" class="text-muted fw-semibold">#{{ booking.id }}</th>
                <td>
                  <div class="fw-bold" style="color: #012d1d">
                    {{ booking.trek_name || booking.trek?.name || `Trek #${booking.trek_id}` }}
                  </div>
                  <div class="d-flex flex-wrap align-items-center gap-1 mt-1">
                    <span class="text-muted small">
                      {{ booking.location || booking.trek?.location }}
                    </span>
                    <span
                      v-if="booking.difficulty || booking.trek?.difficulty"
                      class="so-badge"
                      :class="difficultyBadgeClass(booking.difficulty || booking.trek?.difficulty)"
                    >
                      {{ booking.difficulty || booking.trek?.difficulty }}
                    </span>
                  </div>
                </td>
                <td class="small">
                  {{ booking.start_date || booking.trek?.start_date }} &rarr;
                  {{ booking.end_date || booking.trek?.end_date }}
                </td>
                <td>
                  <span
                    class="so-badge"
                    :class="trekBadgeClass(booking.trek_status || booking.trek?.status)"
                  >
                    {{ booking.trek_status || booking.trek?.status || "—" }}
                  </span>
                </td>
                <td>
                  <span class="so-badge" :class="bookingBadgeClass(booking.status)">
                    {{ booking.status }}
                  </span>
                  <div class="text-muted small mt-1">Payment: {{ booking.payment_status }}</div>
                </td>
                <td class="small">
                  <div>Booked: {{ formatDateTime(booking.booking_date) }}</div>
                  <div v-if="booking.cancelled_at" class="text-danger">
                    Cancelled: {{ formatDateTime(booking.cancelled_at) }}
                  </div>
                </td>
                <td class="text-end">
                  <button
                    v-if="canCancel(booking)"
                    type="button"
                    class="so-btn-danger"
                    :disabled="cancellingId === booking.id"
                    @click="handleCancel(booking)"
                  >
                    {{ cancellingId === booking.id ? "Cancelling..." : "Cancel Booking" }}
                  </button>
                  <span v-else class="text-muted small">—</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>
