package com.snapval.app.ui.result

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
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import coil.compose.AsyncImage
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
    Card(modifier = Modifier.fillMaxWidth()) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(12.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(modifier = Modifier.weight(1f).padding(end = 12.dp)) {
                Text(comp.title, maxLines = 2, style = MaterialTheme.typography.bodyMedium)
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
