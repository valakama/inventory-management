<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card budget-card">
      <div class="budget-header">
        <label for="budget-slider" class="budget-label">{{ t('restocking.budget') }}</label>
        <output for="budget-slider" class="budget-value">{{ formatMoney(budget) }}</output>
      </div>
      <input
        id="budget-slider"
        v-model.number="budget"
        class="budget-slider"
        type="range"
        :min="BUDGET_MIN"
        :max="BUDGET_MAX"
        :step="BUDGET_STEP"
        :aria-valuetext="formatMoney(budget)"
      />
      <div class="budget-scale">
        <span>{{ formatMoney(BUDGET_MIN) }}</span>
        <span>{{ formatMoney(BUDGET_MAX) }}</span>
      </div>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else-if="recommendation">
      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.summary.items') }}</div>
          <div class="stat-value">{{ recommendation.items.length }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.summary.spent') }}</div>
          <div class="stat-value">{{ formatMoney(recommendation.total_cost) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.summary.remaining') }}</div>
          <div class="stat-value">{{ formatMoney(recommendation.remaining_budget) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.summary.leadTime') }}</div>
          <div class="stat-value">{{ recommendation.items.length ? formatDays(recommendation.lead_time_days) : '-' }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommended') }}</h3>
        </div>

        <p v-if="!recommendation.items.length" class="empty-state">{{ t('restocking.empty') }}</p>

        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.growth') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineCost') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in recommendation.items" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td>+{{ item.demand_growth }}</td>
                <td>{{ item.quantity.toLocaleString() }}</td>
                <td>{{ formatMoney(item.unit_cost, 2) }}</td>
                <td><strong>{{ formatMoney(item.line_cost) }}</strong></td>
                <td>{{ formatDays(item.lead_time_days) }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="order-actions">
          <button
            type="button"
            class="place-order"
            :disabled="!canPlaceOrder"
            @click="placeOrder"
          >
            {{ placing ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>
      </div>

      <div v-if="placedOrder" class="notice success" role="status">
        <span>
          {{ t('restocking.success', { number: placedOrder.order_number, days: placedOrder.lead_time_days }) }}
        </span>
        <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
      </div>
      <div v-if="submitError" class="notice danger" role="alert">{{ submitError }}</div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

// Slider bounds are in USD; amounts are converted for display only.
const BUDGET_MIN = 0
const BUDGET_MAX = 100000
const BUDGET_STEP = 500
// Wait for the slider to settle before asking the server for new recommendations.
const DEBOUNCE_MS = 150

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const budget = ref(25000)
    const recommendation = ref(null)
    const loading = ref(true)
    const error = ref(null)
    const placing = ref(false)
    const placedOrder = ref(null)
    const submitError = ref(null)

    let latestRequest = 0
    let debounceTimer = null

    const formatMoney = (amount, decimals = 0) => {
      return decimals
        ? formatCurrencyWithDecimals(amount, currentCurrency.value, decimals)
        : formatCurrency(amount, currentCurrency.value)
    }

    const formatDays = (count) => t('restocking.days', { count })

    const loadRecommendations = async () => {
      const requestId = ++latestRequest
      try {
        const result = await api.getRestockingRecommendations(budget.value)
        // Ignore a response that a newer slider position has already superseded.
        if (requestId !== latestRequest) return
        recommendation.value = result
        error.value = null
      } catch (err) {
        if (requestId !== latestRequest) return
        error.value = t('restocking.loadError', { message: err.message })
      } finally {
        if (requestId === latestRequest) loading.value = false
      }
    }

    watch(budget, () => {
      // A new budget makes the previous confirmation and any error stale.
      placedOrder.value = null
      submitError.value = null
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, DEBOUNCE_MS)
    })

    // The list on screen is only valid for the budget it was computed with. While a
    // refresh is pending the order button stays off, so the order sent always
    // matches what the user is looking at.
    const isUpToDate = computed(() => {
      return recommendation.value && recommendation.value.budget === budget.value
    })

    const canPlaceOrder = computed(() => {
      return Boolean(isUpToDate.value) &&
        recommendation.value.items.length > 0 &&
        !placing.value &&
        !placedOrder.value
    })

    const placeOrder = async () => {
      if (!canPlaceOrder.value) return
      placing.value = true
      submitError.value = null
      try {
        placedOrder.value = await api.submitRestockingOrder({
          budget: recommendation.value.budget,
          items: recommendation.value.items.map(item => ({ sku: item.sku, quantity: item.quantity }))
        })
      } catch (err) {
        const message = err.response?.data?.detail || err.message
        submitError.value = t('restocking.submitError', { message })
      } finally {
        placing.value = false
      }
    }

    onMounted(loadRecommendations)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t,
      BUDGET_MIN,
      BUDGET_MAX,
      BUDGET_STEP,
      budget,
      recommendation,
      loading,
      error,
      placing,
      placedOrder,
      submitError,
      canPlaceOrder,
      placeOrder,
      formatMoney,
      formatDays,
      translateProductName
    }
  }
}
</script>

<style scoped>
.budget-card {
  margin-bottom: 1.5rem;
}

.budget-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 0.75rem;
}

.budget-label {
  font-weight: 600;
  color: #0f172a;
}

.budget-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  accent-color: #2563eb;
  cursor: pointer;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  margin-top: 0.25rem;
  font-size: 0.813rem;
  color: #64748b;
}

.empty-state {
  margin: 0;
  padding: 1.5rem 0;
  color: #64748b;
}

.order-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 1.25rem;
}

.place-order {
  padding: 0.625rem 1.5rem;
  border: none;
  border-radius: 6px;
  background: #2563eb;
  color: #fff;
  font-size: 0.938rem;
  font-weight: 600;
  cursor: pointer;
}

.place-order:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order:focus-visible {
  outline: 2px solid #1d4ed8;
  outline-offset: 2px;
}

.place-order:disabled {
  background: #94a3b8;
  cursor: not-allowed;
}

.notice {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  margin-top: 1rem;
  padding: 0.875rem 1rem;
  border-radius: 6px;
  font-size: 0.938rem;
}

.notice.success {
  background: #dcfce7;
  color: #166534;
}

.notice.success a {
  color: #166534;
  font-weight: 600;
}

.notice.danger {
  background: #fee2e2;
  color: #991b1b;
}
</style>
