package com.snapval.app.ui.result

import android.content.Context
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
import kotlin.math.roundToInt
import com.snapval.app.data.ComparableListing
import com.snapval.app.data.ItemCondition
import com.snapval.app.data.NetPayoutBreakdown
import com.snapval.app.data.formatUsd
import com.snapval.app.viewmodel.UiState

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ValuationScreen(
    uiState: UiState,
    onBack: () -> Unit,
    onConditionSelected: (ItemCondition) -> Unit,
    onRequery: (String) -> Unit,
    onSave: () -> Unit
) {
    val valuation = uiState.valuation

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Estimated Value") },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                    }
                },
                actions = {
                    if (valuation != null) {
                        IconButton(onClick = onSave) {
                            Icon(Icons.Default.Bookmark, contentDescription = "Save item")
                        }
                    }
                }
            )
        }
    ) { padding ->
        if (valuation == null) {
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(padding)
                    .padding(24.dp),
                verticalArrangement = Arrangement.Center,
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Text(uiState.errorMessage ?: "No valuation loaded yet.")
            }
            return@Scaffold
        }

        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            if (uiState.isLoading) {
                item { LinearProgressIndicator(modifier = Modifier.fillMaxWidth()) }
            }

            if (uiState.lastPhotoUri != null) {
                item {
                    AsyncImage(
                        model = uiState.lastPhotoUri,
                        contentDescription = "Captured item",
                        contentScale = ContentScale.Crop,
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(190.dp)
                            .clip(RoundedCornerShape(14.dp))
                    )
                }
            }

            item {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(
                        text = valuation.identification.title,
                        style = MaterialTheme.typography.headlineSmall,
                        fontWeight = FontWeight.SemiBold
                    )
                    Text(
                        text = "${valuation.dataSourceType.name} comps • Confidence: ${valuation.confidence.name}",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.secondary
                    )
                }
            }

            item {
                Card(modifier = Modifier.fillMaxWidth()) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(16.dp),
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        PriceColumn("Low", valuation.priceLowCents.formatUsd())
                        PriceColumn("Median", valuation.priceMedianCents.formatUsd(), emphasize = true)
                        PriceColumn("High", valuation.priceHighCents.formatUsd())
                    }
                }
            }

            item {
                ProfitVerdictCard(netPayouts = valuation.netPayouts)
            }

            if (valuation.identification.clarifyingChips.isNotEmpty()) {
                item {
                    Row(
                        modifier = Modifier.horizontalScroll(rememberScrollState()),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        valuation.identification.clarifyingChips.forEach { chip ->
                            AssistChip(
                                onClick = {
                                    onRequery("${valuation.identification.searchQuery} $chip")
                                },
                                label = { Text(chip) }
                            )
                        }
                    }
                }
            }

            item {
                Text("Condition", style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(6.dp))
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    ItemCondition.entries.forEach { condition ->
                        FilterChip(
                            selected = condition == valuation.condition,
                            onClick = { onConditionSelected(condition) },
                            label = { Text(condition.label) }
                        )
                    }
                }
            }

            item {
                Button(
                    onClick = onSave,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp)
                ) {
                    Text("Save to History", modifier = Modifier.padding(vertical = 4.dp))
                }
            }

            item {
                Text("Estimated Net Payout by Marketplace", style = MaterialTheme.typography.titleMedium)
            }
            items(valuation.netPayouts, key = { it.marketplace.name }) { payout ->
                NetPayoutRow(payout)
            }

            item {
                Text(
                    "Comparable Listings (${valuation.comparables.size})",
                    style = MaterialTheme.typography.titleMedium
                )
            }
            items(valuation.comparables, key = { it.id }) { comp ->
                CompCard(comp)
            }

            item { Spacer(Modifier.height(24.dp)) }
        }
    }
}

@Composable
private fun ProfitVerdictCard(netPayouts: List<NetPayoutBreakdown>) {
    val context = LocalContext.current
    val prefs = remember { context.getSharedPreferences("worthit_goals", Context.MODE_PRIVATE) }

    var buyPriceText by remember { mutableStateOf("") }
    var minProfitText by remember {
        mutableStateOf(prefs.getString("min_profit", "15") ?: "15")
    }
    var minMarginText by remember {
        mutableStateOf(prefs.getString("min_margin", "30") ?: "30")
    }

    val buyPriceUsd = buyPriceText.toDoubleOrNull()
    val minProfitCents = ((minProfitText.toDoubleOrNull() ?: 0.0) * 100).roundToInt()
    val minMarginPct = minMarginText.toDoubleOrNull() ?: 0.0
    val bestPayout = netPayouts.maxByOrNull { it.netPayoutCents }

    val (verdictLabel, accentColor, summaryText) = if (buyPriceUsd == null || buyPriceUsd < 0 || bestPayout == null) {
        Triple(null, MaterialTheme.colorScheme.outline, "Enter what you're paying to check your profit, margin, and Worth It verdict.")
    } else {
        val buyCents = (buyPriceUsd * 100).roundToInt()
        val profitCents = bestPayout.netPayoutCents - buyCents
        val marginPct = if (bestPayout.grossSaleCents > 0) {
            (profitCents.toDouble() / bestPayout.grossSaleCents.toDouble()) * 100.0
        } else {
            0.0
        }
        val roiText = if (buyCents > 0) {
            "${((profitCents.toDouble() / buyCents.toDouble()) * 100.0).roundToInt()}% ROI"
        } else {
            "Free find"
        }
        val verdict = when {
            profitCents > 0 && profitCents >= minProfitCents && marginPct >= minMarginPct ->
                Triple("✓ WORTH IT!", Color(0xFF16A34A), "Best on ${bestPayout.marketplace.label}: ${profitCents.formatUsd()} profit (${marginPct.roundToInt()}% margin • $roiText)")
            profitCents > 0 ->
                Triple("CLOSE", Color(0xFFD97706), "Best on ${bestPayout.marketplace.label}: ${profitCents.formatUsd()} profit (${marginPct.roundToInt()}% margin • $roiText)")
            else ->
                Triple("PASS", Color(0xFFDC2626), "Best on ${bestPayout.marketplace.label}: ${profitCents.formatUsd()} profit (${marginPct.roundToInt()}% margin • $roiText)")
        }
        verdict
    }

    Card(
        modifier = Modifier.fillMaxWidth(),
        border = BorderStroke(if (verdictLabel != null) 2.dp else 1.dp, accentColor),
        colors = CardDefaults.cardColors(
            containerColor = if (verdictLabel != null) {
                accentColor.copy(alpha = 0.10f)
            } else {
                MaterialTheme.colorScheme.surface
            }
        )
    ) {
        Column(
            modifier = Modifier.fillMaxWidth().padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text("Is it worth it?", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
                if (verdictLabel != null) {
                    Surface(
                        shape = RoundedCornerShape(999.dp),
                        color = accentColor
                    ) {
                        Text(
                            text = verdictLabel,
                            color = Color.White,
                            fontWeight = FontWeight.Bold,
                            style = MaterialTheme.typography.labelLarge,
                            modifier = Modifier.padding(horizontal = 12.dp, vertical = 4.dp)
                        )
                    }
                }
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                OutlinedTextField(
                    value = buyPriceText,
                    onValueChange = { buyPriceText = it },
                    label = { Text("Cost ($)") },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                    modifier = Modifier.weight(1f)
                )
                OutlinedTextField(
                    value = minProfitText,
                    onValueChange = {
                        minProfitText = it
                        prefs.edit().putString("min_profit", it).apply()
                    },
                    label = { Text("Min $") },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                    modifier = Modifier.weight(1f)
                )
                OutlinedTextField(
                    value = minMarginText,
                    onValueChange = {
                        minMarginText = it
                        prefs.edit().putString("min_margin", it).apply()
                    },
                    label = { Text("Min %") },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
                    modifier = Modifier.weight(1f)
                )
            }

            Text(
                text = summaryText,
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurface
            )
        }
    }
}

@Composable
private fun PriceColumn(label: String, value: String, emphasize: Boolean = false) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) {
        Text(label, style = MaterialTheme.typography.labelMedium)
        Text(
            text = value,
            style = if (emphasize) {
                MaterialTheme.typography.headlineMedium
            } else {
                MaterialTheme.typography.titleLarge
            },
            fontWeight = if (emphasize) FontWeight.Bold else FontWeight.Medium,
            color = if (emphasize) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurface
        )
    }
}

@Composable
private fun NetPayoutRow(payout: NetPayoutBreakdown) {
    Card(modifier = Modifier.fillMaxWidth()) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(12.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column {
                Text(payout.marketplace.label, fontWeight = FontWeight.SemiBold)
                Text(
                    text = "Fees: ${payout.platformFeeCents.formatUsd()} • Ship: ${payout.estimatedShippingCents.formatUsd()}",
                    style = MaterialTheme.typography.bodySmall
                )
            }
            Text(
                text = payout.netPayoutCents.formatUsd(),
                style = MaterialTheme.typography.titleMedium,
                color = MaterialTheme.colorScheme.primary,
                fontWeight = FontWeight.Bold
            )
        }
    }
}

@Composable
private fun CompCard(comp: ComparableListing) {
    val uriHandler = LocalUriHandler.current
    val url = comp.listingUrl
    Card(
        modifier = Modifier.fillMaxWidth(),
        onClick = {
            if (!url.isNullOrBlank()) {
                try {
                    uriHandler.openUri(url)
                } catch (_: Exception) {
                    // Ignore if no browser handler is available
                }
            }
        },
        enabled = !url.isNullOrBlank()
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(12.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(modifier = Modifier.weight(1f).padding(end = 12.dp)) {
                Text(
                    text = if (!url.isNullOrBlank()) "${comp.title} ↗" else comp.title,
                    maxLines = 2,
                    style = MaterialTheme.typography.bodyMedium
                )
                Text(
                    text = "${comp.marketplace.label} • ${if (comp.isSold) "Sold" else "Active"} • ${comp.condition.label}",
                    style = MaterialTheme.typography.bodySmall
                )
            }
            Text(
                text = comp.totalPriceCents.formatUsd(),
                fontWeight = FontWeight.SemiBold
            )
        }
    }
}
