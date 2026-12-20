<script setup>
import { computed, onMounted, ref } from "vue";
import api from "../../services/api";
import auth from "../../store/auth";

const dashboard = ref({
  upcoming_treks: [],
  active_bookings: [],
  booked_trek_ids: [],
  completed_count: 0,
  cancelled_count: 0,
});
const loading = ref(true);
const errorMessage = ref("");

const nextBooking = computed(() => dashboard.value.active_bookings[0] || null);

const COVER_IMAGES = [
  "https://lh3.googleusercontent.com/aida-public/AB6AXuChhg6-SrAP-6ayn3cNzBJVow8rKXAe-vNw8I-wgoyPRfBPCkft9_Zi1Sw0cyWSIJ19Z2Hq9me4GrhzIGVYxTwUAEXnFn-yiWg2O4aDsF1Lv8PqB-EsU-r90N01BoivPUKGbP1pIj575AT9wDAHNo7ukCGnM8cnKzaD-qgM2at80EQxvPdSEOfhzv6yPmcejQRCuVwLc-FZjs5_FGm2hrUTmBROAcmQvLc6I8FvhxM",
  "https://lh3.googleusercontent.com/aida-public/AB6AXuDDRRU1zbb1XrCwHtIA5dTsn0Sh8hviWIL_aSoQQ0MQ6ct36Ghaiiqd9KYRdq1JniJ7rNZHak_q-WowP9pMTxh9F5W8Z2rPFFugvdmsAzOx5LxrdHYxHKBE0C-mDr2Wb3zRtDklMcGxvsKyLNRqemlYqT3V7E1How8ukti0okrVW4kKkRCnwk3mXZrIzbQoDUJJjypI9P4-kkpPaQZ1LzpdSqgjBGmkpQ1De7ncmfo",
  "https://lh3.googleusercontent.com/aida-public/AB6AXuCEo-G17PimJaPVX8nT0ptBnBzDzDToDnwqxqrwpjOy9_2l0WCyoDAFwoqZFtXFAxWtBXAjHFSroAF3_xeSo7a2_ehaTmpguBeUwW772NxGSK2dd83gr21swxhLAJ5ifU6tCGVTM3TtbjFDWFxuSxe1Rs7vhF5YcQyj1fFiuKuQe6YcZJcExF5d2hbkQlA-27WTssr8AiN6pcfHAESoXV6Pws36Xj8y6q9EkvjHcww",
];

function coverStyle(index) {
  const img = COVER_IMAGES[index % COVER_IMAGES.length];
  return {
    backgroundImage: `linear-gradient(180deg, rgba(1,45,29,0.18), rgba(1,45,29,0.58)), url('${img}')`,
  };
}

function statusBadgeClass(status) {
  const map = {
    Approved: "so-badge-blue",
    Open: "so-badge-mint",
    Closed: "so-badge-slate",
    Ongoing: "so-badge-blue",
    Completed: "so-badge-dark",
    Booked: "so-badge-mint",
    Cancelled: "so-badge-red",
  };
  return map[status] || "so-badge-slate";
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

function isBooked(trekId) {
  return dashboard.value.booked_trek_ids.includes(trekId);
}

async function fetchDashboard() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const data = await api.get("/user/dashboard");
    dashboard.value = {
      upcoming_treks: data.upcoming_treks || [],
      active_bookings: data.active_bookings || [],
      booked_trek_ids: data.booked_trek_ids || [],
      completed_count: data.completed_count ?? 0,
      cancelled_count: data.cancelled_count ?? 0,
    };
  } catch (err) {
    errorMessage.value = err.message || "Failed to load trekker dashboard.";
  } finally {
    loading.value = false;
  }
}

onMounted(fetchDashboard);
</script>

<template>
  <div>
    <!-- Welcome Header -->
    <div class="d-flex flex-wrap justify-content-between align-items-end gap-3 mb-4">
      <div>
        <span class="so-eyebrow-sm">Trekker Portal</span>
        <h1 class="so-page-title">
          Welcome, {{ auth.user?.full_name || "Trekker" }}
        </h1>
        <p class="so-page-sub">
          Your confirmed expeditions, trip history, and upcoming mountain departures
        </p>
      </div>
      <div class="d-flex flex-wrap align-items-center gap-2">
        <RouterLink to="/user/treks" class="so-btn-primary">Explore Treks</RouterLink>
        <button type="button" class="so-btn-outline" :disabled="loading" @click="fetchDashboard">
          {{ loading ? "Refreshing..." : "Refresh" }}
        </button>
      </div>
    </div>

    <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
      {{ errorMessage }}
    </div>

    <!-- Spotlight Next Upcoming Expedition -->
    <div v-if="nextBooking" class="so-card mb-4 overflow-hidden">
      <div class="row g-0">
        <div class="col-md-5 so-spotlight-media" :style="coverStyle(0)">
          <span class="so-spotlight-chip">
            <span class="material-symbols-outlined" style="font-size: 0.9rem">schedule</span>
            {{ nextBooking.trek?.duration_days || "—" }} Day(s)
          </span>
        </div>
        <div class="col-md-7 p-4 d-flex flex-column justify-content-between">
          <div>
            <div class="d-flex justify-content-between align-items-center gap-2 mb-2">
              <span class="so-eyebrow-sm mb-0">Next Upcoming Expedition</span>
              <span class="small text-muted fw-semibold">Booking #{{ nextBooking.id }}</span>
            </div>
            <h2 class="so-card-title mb-2" style="font-size: 1.35rem">
              {{ nextBooking.trek?.name || `Trek #${nextBooking.trek_id}` }}
            </h2>
            <div class="d-flex flex-wrap gap-2 mb-3">
              <span class="so-badge" :class="statusBadgeClass(nextBooking.trek?.status || nextBooking.status)">
                {{ nextBooking.trek?.status || nextBooking.status }}
              </span>
              <span class="so-badge so-badge-blue">
                {{ nextBooking.trek?.start_date }} &rarr; {{ nextBooking.trek?.end_date }}
              </span>
              <span class="so-badge so-badge-mint">
                Payment: {{ nextBooking.payment_status }}
              </span>
            </div>
          </div>

          <div class="d-flex flex-wrap justify-content-between align-items-center gap-3 pt-3 border-top">
            <div>
              <div class="small text-muted" style="font-size: 0.66rem; font-weight: 700; text-transform: uppercase">
                Lead Guide
              </div>
              <div class="fw-bold" style="color: #012d1d; font-size: 0.9rem">
                {{ nextBooking.trek?.assigned_staff?.full_name || "Assigned Guide" }}
              </div>
            </div>
            <RouterLink to="/user/bookings" class="so-btn-primary">
              View Booking History &rarr;
            </RouterLink>
          </div>
        </div>
      </div>
    </div>

    <div
      v-else-if="!loading"
      class="so-card p-4 mb-4 d-flex flex-wrap align-items-center justify-content-between gap-3"
      style="background: linear-gradient(135deg, #012d1d 0%, #1b4332 100%); color: #ffffff; border: 0"
    >
      <div>
        <div class="fw-bold fs-5 mb-1">Ready for your next summit?</div>
        <div style="color: #c1ecd4; font-size: 0.88rem">
          Browse open expeditions with real-time slot availability and instant confirmation.
        </div>
      </div>
      <RouterLink to="/user/treks" class="so-btn-secondary">
        Explore Open Expeditions &rarr;
      </RouterLink>
    </div>

    <!-- 3 KPI Cards -->
    <div class="row g-3 mb-4">
      <div class="col-md-4">
        <div class="so-kpi-card so-kpi-accent-mint">
          <div class="d-flex justify-content-between align-items-start">
            <span class="so-kpi-label">Active Bookings</span>
            <span class="so-kpi-icon so-kpi-icon-mint">
              <span class="material-symbols-outlined" style="font-size: 1.15rem">hiking</span>
            </span>
          </div>
          <div class="so-kpi-value" style="color: #1b4332">{{ dashboard.active_bookings.length }}</div>
          <div class="so-kpi-sub">Currently confirmed treks</div>
        </div>
      </div>

      <div class="col-md-4">
        <div class="so-kpi-card so-kpi-accent-primary">
          <div class="d-flex justify-content-between align-items-start">
            <span class="so-kpi-label">Completed Treks</span>
            <span class="so-kpi-icon">
              <span class="material-symbols-outlined" style="font-size: 1.15rem">landscape</span>
            </span>
          </div>
          <div class="so-kpi-value">{{ dashboard.completed_count }}</div>
          <div class="so-kpi-sub">Finished expeditions</div>
        </div>
      </div>

      <div class="col-md-4">
        <div class="so-kpi-card so-kpi-accent-orange">
          <div class="d-flex justify-content-between align-items-start">
            <span class="so-kpi-label">Cancelled Bookings</span>
            <span class="so-kpi-icon so-kpi-icon-orange">
              <span class="material-symbols-outlined" style="font-size: 1.15rem">event_busy</span>
            </span>
          </div>
          <div class="so-kpi-value">{{ dashboard.cancelled_count }}</div>
          <div class="so-kpi-sub">Past cancellations</div>
        </div>
      </div>
    </div>

    <!-- Active Bookings Snapshot Table -->
    <section class="so-card mb-4" aria-labelledby="active-bookings-heading">
      <div class="so-card-header">
        <h2 id="active-bookings-heading" class="so-card-title">
          Active Bookings Snapshot
        </h2>
        <RouterLink to="/user/bookings" class="small fw-semibold text-decoration-none" style="color: #a33e00">
          Full booking history &rarr;
        </RouterLink>
      </div>
      <div tabindex="0" role="region" aria-labelledby="active-bookings-heading" class="so-table-wrap">
        <table class="so-table">
          <thead>
            <tr>
              <th scope="col">Booking ID</th>
              <th scope="col">Trek &amp; Location</th>
              <th scope="col">Dates</th>
              <th scope="col">Trek Status</th>
              <th scope="col">Staff Guide</th>
              <th scope="col">Booked On</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading">
              <td colspan="6" class="text-center text-muted py-4">Loading active bookings...</td>
            </tr>
            <tr v-else-if="!dashboard.active_bookings.length">
              <td colspan="6" class="text-center text-muted py-4">
                You have no active bookings yet.
                <RouterLink to="/user/treks" class="ms-1 fw-semibold" style="color: #1b4332">
                  Browse open treks
                </RouterLink>
              </td>
            </tr>
            <tr v-for="booking in dashboard.active_bookings" :key="booking.id">
              <th scope="row" class="text-muted fw-semibold">#{{ booking.id }}</th>
              <td>
                <div class="fw-bold" style="color: #012d1d">
                  {{ booking.trek?.name || `Trek #${booking.trek_id}` }}
                </div>
                <div class="text-muted small">{{ booking.trek?.location }}</div>
              </td>
              <td class="small">
                <div>{{ booking.trek?.start_date }} &rarr; {{ booking.trek?.end_date }}</div>
                <div class="text-muted">{{ booking.trek?.duration_days }} day(s)</div>
              </td>
              <td>
                <span class="so-badge" :class="statusBadgeClass(booking.trek?.status || booking.status)">
                  {{ booking.trek?.status || booking.status }}
                </span>
              </td>
              <td class="small">{{ booking.trek?.assigned_staff?.full_name || "Assigned" }}</td>
              <td class="small text-muted">{{ formatDateTime(booking.booking_date) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Recommended / Upcoming Treks -->
    <section aria-labelledby="upcoming-treks-heading">
      <div class="d-flex justify-content-between align-items-center mb-3">
        <div>
          <h2 id="upcoming-treks-heading" class="so-card-title" style="font-size: 1.15rem">
            Recommended Upcoming Treks
          </h2>
          <div class="text-muted small">Open and approved departures accepting trekkers</div>
        </div>
        <RouterLink to="/user/treks" class="small fw-semibold text-decoration-none" style="color: #1b4332">
          Explore All &rarr;
        </RouterLink>
      </div>

      <div v-if="loading" class="so-card p-4 text-center text-muted">Loading upcoming treks...</div>

      <div v-else-if="!dashboard.upcoming_treks.length" class="so-card p-4 text-center text-muted">
        No upcoming Approved or Open treks scheduled right now.
      </div>

      <div v-else class="row g-4">
        <div
          v-for="(trek, idx) in dashboard.upcoming_treks"
          :key="trek.id"
          class="col-md-6 col-lg-4"
        >
          <div class="so-card h-100 d-flex flex-column">
            <div class="so-trek-cover" :style="coverStyle(idx)">
              <span class="so-cover-days">{{ trek.duration_days }} DAYS</span>
              <span class="so-badge" :class="statusBadgeClass(trek.status)">{{ trek.status }}</span>
            </div>
            <div class="p-3 d-flex flex-column flex-grow-1">
              <div class="text-uppercase small fw-bold text-muted" style="font-size: 0.65rem; letter-spacing: 0.06em">
                {{ trek.location }}
              </div>
              <h3 class="so-card-title mt-1 mb-2">{{ trek.name }}</h3>
              <div class="small text-muted mb-2">
                <strong>Dates:</strong> {{ trek.start_date }} &rarr; {{ trek.end_date }}
              </div>
              <div class="d-flex flex-wrap gap-1 mb-3">
                <span class="so-badge" :class="difficultyBadgeClass(trek.difficulty)">
                  {{ trek.difficulty }}
                </span>
                <span class="so-badge so-badge-blue">
                  {{ trek.available_slots }} / {{ trek.total_slots }} slots left
                </span>
                <span v-if="isBooked(trek.id)" class="so-badge so-badge-dark">
                  Already Booked
                </span>
              </div>
              <div class="mt-auto pt-2 border-top d-flex justify-content-between align-items-center">
                <span class="fw-bold small" style="color: #012d1d">
                  &#8377;{{ ((trek.duration_days || 1) * 1500).toLocaleString("en-IN") }}
                </span>
                <RouterLink to="/user/treks" class="small fw-bold text-decoration-none" style="color: #1b4332">
                  {{ isBooked(trek.id) ? "View in Treks →" : "View & Book →" }}
                </RouterLink>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.so-spotlight-media {
  position: relative;
  min-height: 220px;
  background-color: #012d1d;
  background-size: cover;
  background-position: center;
  padding: 1rem;
}

.so-spotlight-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  background: rgba(1, 45, 29, 0.88);
  color: #ffffff;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.3rem 0.65rem;
  border-radius: 0.35rem;
}

.so-trek-cover {
  height: 150px;
  background-color: #1b4332;
  background-size: cover;
  background-position: center;
  padding: 0.75rem;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
}

.so-cover-days {
  background: rgba(1, 45, 29, 0.9);
  color: #ffffff;
  font-size: 0.65rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  padding: 0.24rem 0.55rem;
  border-radius: 0.3rem;
}
</style>
