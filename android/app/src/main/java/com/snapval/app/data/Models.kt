package com.snapval.app.data

import com.google.gson.annotations.SerializedName

enum class ItemCondition(val label: String) {
    NEW("New"),
    LIKE_NEW("Like New"),
    GOOD("Good"),
    FAIR("Fair"),
    PARTS("For Parts")
}

enum class Marketplace(val label: String) {
    EBAY("eBay"),
    MERCARI("Mercari"),
    POSHMARK("Poshmark"),
    FACEBOOK_MARKETPLACE("FB Marketplace"),
    DEPOP("Depop")
}

enum class CompSourceType {
    SOLD,
    ACTIVE,
    MIXED
}

enum class ConfidenceLevel {
    HIGH,
    MEDIUM,
    LOW
}

data class IdentificationResult(
    val title: String,
    val brand: String? = null,
    val model: String? = null,
    val category: String? = null,
    @SerializedName("search_query") val searchQuery: String,
    @SerializedName("suggested_condition") val suggestedCondition: ItemCondition = ItemCondition.GOOD,
    val confidence: Double = 0.5,
    @SerializedName("clarifying_chips") val clarifyingChips: List<String> = emptyList(),
    @SerializedName("used_mock") val usedMock: Boolean = false
)

data class ComparableListing(
    val id: String,
    val marketplace: Marketplace,
    val title: String,
    val condition: ItemCondition,
    @SerializedName("price_cents") val priceCents: Int,
    @SerializedName("shipping_cents") val shippingCents: Int,
    @SerializedName("total_price_cents") val totalPriceCents: Int,
    @SerializedName("is_sold") val isSold: Boolean,
    @SerializedName("sold_or_listed_at") val soldOrListedAt: String? = null,
    @SerializedName("image_url") val imageUrl: String? = null,
    @SerializedName("listing_url") val listingUrl: String? = null
)

data class NetPayoutBreakdown(
    val marketplace: Marketplace,
    @SerializedName("gross_sale_cents") val grossSaleCents: Int,
    @SerializedName("platform_fee_cents") val platformFeeCents: Int,
    @SerializedName("estimated_shipping_cents") val estimatedShippingCents: Int,
    @SerializedName("net_payout_cents") val netPayoutCents: Int
)

data class ValuationResponse(
    val identification: IdentificationResult,
    val condition: ItemCondition,
    @SerializedName("price_low_cents") val priceLowCents: Int,
    @SerializedName("price_median_cents") val priceMedianCents: Int,
    @SerializedName("price_high_cents") val priceHighCents: Int,
    val currency: String = "USD",
    @SerializedName("data_source_type") val dataSourceType: CompSourceType,
    val confidence: ConfidenceLevel,
    val comparables: List<ComparableListing>,
    @SerializedName("net_payouts") val netPayouts: List<NetPayoutBreakdown>,
    @SerializedName("used_mock_comps") val usedMockComps: Boolean = false
)

fun Int.formatUsd(): String = String.format("$%.2f", this / 100.0)
