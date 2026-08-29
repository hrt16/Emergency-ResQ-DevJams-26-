package com.example.hydra.ui

import androidx.camera.core.Preview
import androidx.camera.view.PreviewView
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.*
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import com.example.hydra.models.AudioState
import com.example.hydra.models.BoundingBox
import com.example.hydra.models.EvacuationDirective
import kotlin.math.max
import kotlin.math.min

// Stitch Kinetic Response Design System Tokens
private val ColorTacticalVoid = Color(0xFF050505)
private val ColorTacticalSurface = Color(0xDD131313)
private val ColorTacticalCard = Color(0xEE1C1B1B)
private val ColorNeonGreen = Color(0xFF39FF14)
private val ColorTacticalCyan = Color(0xFF00F3FF)
private val ColorEmergencyRed = Color(0xFFFF3131)
private val ColorSmokeAmber = Color(0xFFF97316)
private val ColorMutedBorder = Color(0xFF3C4B35)
private val ColorTextMuted = Color(0xFF85967C)

@Composable
fun CameraDetectionScreen(
    currentNodeId: String,
    onNodeIdChanged: (String) -> Unit,
    serverIp: String,
    onServerIpChanged: (String) -> Unit,
    isConnected: Boolean,
    isStreaming: Boolean,
    onToggleStreaming: () -> Unit,
    detectedBoxes: List<BoundingBox>,
    audioState: AudioState,
    evacuationDirective: EvacuationDirective,
    onVoiceDictateClicked: () -> Unit,
    onResolveCashPrompt: (String) -> Unit,
    onSurfaceProviderReady: (Preview.SurfaceProvider) -> Unit = {},
    isModelReady: Boolean = true,
    modifier: Modifier = Modifier
) {
    val fireCount = detectedBoxes.count { it.className == "fire" }
    val smokeCount = detectedBoxes.count { it.className == "smoke" }
    val humanCount = detectedBoxes.count { it.className == "human" }
    val isEmergency = fireCount > 0 || evacuationDirective.warningLevel in listOf("RED_ALERT", "EVACUATE_IMMEDIATE", "CRITICAL_HAZARD")

    var showNodeDialog by remember { mutableStateOf(false) }
    var showIpDialog by remember { mutableStateOf(false) }

    // Pulsing animation for active emergency state
    val infiniteTransition = rememberInfiniteTransition(label = "pulse")
    val emergencyAlpha by infiniteTransition.animateFloat(
        initialValue = 0.82f,
        targetValue = 1.0f,
        animationSpec = infiniteRepeatable(
            animation = tween(600, easing = LinearEasing),
            repeatMode = RepeatMode.Reverse
        ),
        label = "emergencyAlpha"
    )

    Box(
        modifier = modifier
            .fillMaxSize()
            .background(ColorTacticalVoid)
    ) {
        // Camera Preview Area & Overlay Bounding Boxes
        Box(modifier = Modifier.fillMaxSize()) {
            // Live Camera Preview
            AndroidView(
                factory = { ctx ->
                    PreviewView(ctx).apply {
                        this.scaleType = PreviewView.ScaleType.FILL_CENTER
                        onSurfaceProviderReady(this.surfaceProvider)
                    }
                },
                modifier = Modifier.fillMaxSize()
            )

            // Live Camera Detection Canvas Area with HUD Brackets
            Canvas(modifier = Modifier.fillMaxSize()) {
                val canvasWidth = size.width
                val canvasHeight = size.height

                // Center Tactical Crosshair HUD Reticle (Subtle)
                val cx = canvasWidth / 2f
                val cy = canvasHeight / 2f
                val reticleSize = 16.dp.toPx()
                val reticleColor = Color(0x3300F3FF)

                drawLine(reticleColor, Offset(cx - reticleSize, cy), Offset(cx - 4.dp.toPx(), cy), strokeWidth = 1.5.dp.toPx())
                drawLine(reticleColor, Offset(cx + 4.dp.toPx(), cy), Offset(cx + reticleSize, cy), strokeWidth = 1.5.dp.toPx())
                drawLine(reticleColor, Offset(cx, cy - reticleSize), Offset(cx, cy - 4.dp.toPx()), strokeWidth = 1.5.dp.toPx())
                drawLine(reticleColor, Offset(cx, cy + 4.dp.toPx()), Offset(cx, cy + reticleSize), strokeWidth = 1.5.dp.toPx())

                // Draw Detected Bounding Boxes with Track IDs & Tactical Corner Brackets
                detectedBoxes.forEach { box ->
                    val color = when (box.className) {
                        "fire" -> ColorEmergencyRed
                        "smoke" -> ColorSmokeAmber
                        "human" -> ColorTacticalCyan
                        else -> ColorNeonGreen
                    }

                    val left = box.xmin * canvasWidth
                    val top = box.ymin * canvasHeight
                    val width = (box.xmax - box.xmin) * canvasWidth
                    val height = (box.ymax - box.ymin) * canvasHeight
                    val right = left + width
                    val bottom = top + height

                    // Box Border (Semi-transparent inner fill + outer stroke)
                    drawRect(
                        color = color.copy(alpha = 0.12f),
                        topLeft = Offset(left, top),
                        size = Size(width, height)
                    )

                    drawRect(
                        color = color,
                        topLeft = Offset(left, top),
                        size = Size(width, height),
                        style = Stroke(width = 2.dp.toPx())
                    )

                    // Tactical HUD Corner L-Brackets for high-tech look
                    val cornerLen = min(width * 0.25f, min(height * 0.25f, 24.dp.toPx()))
                    val cornerStroke = 3.5.dp.toPx()

                    // Top-Left
                    drawLine(color, Offset(left, top), Offset(left + cornerLen, top), cornerStroke)
                    drawLine(color, Offset(left, top), Offset(left, top + cornerLen), cornerStroke)
                    // Top-Right
                    drawLine(color, Offset(right, top), Offset(right - cornerLen, top), cornerStroke)
                    drawLine(color, Offset(right, top), Offset(right, top + cornerLen), cornerStroke)
                    // Bottom-Left
                    drawLine(color, Offset(left, bottom), Offset(left + cornerLen, bottom), cornerStroke)
                    drawLine(color, Offset(left, bottom), Offset(left, bottom - cornerLen), cornerStroke)
                    // Bottom-Right
                    drawLine(color, Offset(right, bottom), Offset(right - cornerLen, bottom), cornerStroke)
                    drawLine(color, Offset(right, bottom), Offset(right, bottom - cornerLen), cornerStroke)

                    // Track ID & Class Label Badge (e.g., "HUMAN #1 98%", "FIRE #2 94%")
                    val trackSuffix = if (box.trackId > 0) " #${box.trackId}" else ""
                    val label = "${box.className.uppercase()}$trackSuffix ${(box.confidence * 100).toInt()}%"

                    val badgePadding = 5.dp.toPx()
                    val badgeHeight = 18.dp.toPx()
                    val badgeWidth = (label.length * 8.2f).dp.toPx()
                    val badgeTop = max(top - badgeHeight - 2.dp.toPx(), 4.dp.toPx())

                    // Badge Background
                    drawRect(
                        color = color,
                        topLeft = Offset(left, badgeTop),
                        size = Size(badgeWidth, badgeHeight)
                    )

                    drawContext.canvas.nativeCanvas.apply {
                        val paint = android.graphics.Paint().apply {
                            this.color = android.graphics.Color.BLACK
                            this.textSize = 11.5.sp.toPx()
                            this.typeface = android.graphics.Typeface.DEFAULT_BOLD
                            this.isAntiAlias = true
                        }
                        drawText(
                            label,
                            left + badgePadding,
                            badgeTop + badgeHeight - 4.dp.toPx(),
                            paint
                        )
                    }
                }
            }
        }

        // Top HUD: Mission-Critical Status Bar & Emergency Alert Banner
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(12.dp)
                .align(Alignment.TopCenter)
        ) {
            // Dynamic Warning Level Banner (Feedback from Laptop RAG/Ollama)
            val bannerColor = if (isEmergency) ColorEmergencyRed.copy(alpha = emergencyAlpha) else Color(0xEE131313)
            val bannerBorder = if (isEmergency) ColorEmergencyRed else ColorNeonGreen

            Surface(
                shape = RoundedCornerShape(8.dp),
                color = bannerColor,
                border = BorderStroke(1.5.dp, bannerBorder),
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(bottom = 8.dp)
            ) {
                Row(
                    modifier = Modifier.padding(horizontal = 14.dp, vertical = 8.dp),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(
                            text = if (isEmergency) "🚨 FIRE ALERT - EVACUATE" else "🛡️ ALL CLEAR - ROUTE MONITORING",
                            color = if (isEmergency) Color.White else ColorNeonGreen,
                            fontSize = 13.sp,
                            fontWeight = FontWeight.ExtraBold,
                            fontFamily = FontFamily.Monospace
                        )
                    }
                    if (evacuationDirective.rescuePath.isNotEmpty()) {
                        Surface(
                            shape = RoundedCornerShape(4.dp),
                            color = ColorTacticalVoid,
                            border = BorderStroke(1.dp, if (isEmergency) ColorEmergencyRed else ColorNeonGreen)
                        ) {
                            Text(
                                text = "DEST: ${evacuationDirective.rescuePath.last()}",
                                color = if (isEmergency) ColorEmergencyRed else ColorNeonGreen,
                                fontSize = 11.sp,
                                fontWeight = FontWeight.Bold,
                                fontFamily = FontFamily.Monospace,
                                modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp)
                            )
                        }
                    }
                }
            }

            // Connection, AI State & Active Node Chip
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(ColorTacticalSurface, RoundedCornerShape(8.dp))
                    .border(1.dp, ColorMutedBorder, RoundedCornerShape(8.dp))
                    .padding(8.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    modifier = Modifier.clickable { showIpDialog = true }
                ) {
                    Box(
                        modifier = Modifier
                            .size(8.dp)
                            .background(
                                if (isConnected) ColorNeonGreen else ColorEmergencyRed,
                                CircleShape
                            )
                    )
                    Spacer(modifier = Modifier.width(6.dp))
                    Text(
                        text = if (isConnected) "ONLINE" else "OFFLINE",
                        color = if (isConnected) ColorNeonGreen else ColorEmergencyRed,
                        fontSize = 11.sp,
                        fontWeight = FontWeight.Bold,
                        fontFamily = FontFamily.Monospace
                    )
                }

                Row(verticalAlignment = Alignment.CenterVertically) {
                    Surface(
                        shape = RoundedCornerShape(4.dp),
                        color = ColorTacticalVoid,
                        border = BorderStroke(1.dp, ColorTacticalCyan.copy(alpha = 0.6f)),
                        modifier = Modifier.padding(end = 6.dp)
                    ) {
                        Text(
                            text = "● AI ACTIVE",
                            color = ColorTacticalCyan,
                            fontSize = 10.sp,
                            fontWeight = FontWeight.Bold,
                            fontFamily = FontFamily.Monospace,
                            modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp)
                        )
                    }

                    Surface(
                        shape = RoundedCornerShape(4.dp),
                        color = ColorTacticalVoid,
                        border = BorderStroke(1.dp, ColorMutedBorder),
                        modifier = Modifier.clickable { showNodeDialog = true }
                    ) {
                        Text(
                            text = "NODE: $currentNodeId ✎",
                            color = Color.White,
                            fontSize = 11.sp,
                            fontWeight = FontWeight.Bold,
                            fontFamily = FontFamily.Monospace,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp)
                        )
                    }
                }
            }

            Spacer(modifier = Modifier.height(6.dp))

            // Real-Time Tactical Hazard Counters Bar
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(6.dp)
            ) {
                TacticalStatBadge(
                    label = "VICTIMS DETECTED",
                    value = humanCount.toString(),
                    color = if (humanCount > 0) ColorTacticalCyan else ColorTextMuted,
                    modifier = Modifier.weight(1f)
                )
                TacticalStatBadge(
                    label = "FIRE STATUS",
                    value = if (fireCount > 0) "YES ($fireCount)" else "NO",
                    color = if (fireCount > 0) ColorEmergencyRed else ColorTextMuted,
                    isAlert = fireCount > 0,
                    modifier = Modifier.weight(1f)
                )
                TacticalStatBadge(
                    label = "SMOKE STATUS",
                    value = if (smokeCount > 0) "YES ($smokeCount)" else "NO",
                    color = if (smokeCount > 0) ColorSmokeAmber else ColorTextMuted,
                    modifier = Modifier.weight(1f)
                )
            }
        }

        // Bottom HUD: Dynamic Evacuation Route & Tactical Directives
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(12.dp)
                .align(Alignment.BottomCenter)
        ) {
            // Actionable Instructions Box from Laptop RAG/Ollama
            if (evacuationDirective.actionableInstructions.isNotEmpty()) {
                Surface(
                    shape = RoundedCornerShape(8.dp),
                    color = ColorTacticalCard,
                    border = BorderStroke(1.dp, if (isEmergency) ColorEmergencyRed else ColorTacticalCyan.copy(alpha = 0.5f)),
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(bottom = 8.dp)
                ) {
                    Column(modifier = Modifier.padding(12.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text(
                                text = "🧭 RESCUE DIRECTIVE",
                                color = ColorTacticalCyan,
                                fontSize = 11.sp,
                                fontWeight = FontWeight.ExtraBold,
                                fontFamily = FontFamily.Monospace
                            )
                        }
                        Spacer(modifier = Modifier.height(3.dp))
                        Text(
                            text = evacuationDirective.actionableInstructions,
                            color = Color.White,
                            fontSize = 13.sp,
                            fontWeight = FontWeight.Medium
                        )

                        if (evacuationDirective.rescuePath.isNotEmpty()) {
                            Spacer(modifier = Modifier.height(6.dp))
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(4.dp)
                            ) {
                                Text(
                                    text = "PATH: ",
                                    color = ColorTextMuted,
                                    fontSize = 10.sp,
                                    fontWeight = FontWeight.Bold,
                                    fontFamily = FontFamily.Monospace
                                )
                                Text(
                                    text = evacuationDirective.rescuePath.joinToString(" ➔ "),
                                    color = ColorNeonGreen,
                                    fontSize = 12.sp,
                                    fontWeight = FontWeight.Bold,
                                    fontFamily = FontFamily.Monospace
                                )
                            }
                        }
                    }
                }
            }

            // Audio Transcript display if available
            if (audioState.transcript.isNotEmpty()) {
                Surface(
                    shape = RoundedCornerShape(6.dp),
                    color = ColorTacticalCard,
                    border = BorderStroke(1.dp, ColorMutedBorder),
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(bottom = 6.dp)
                ) {
                    Row(
                        modifier = Modifier.padding(8.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            text = "🎤 \"${audioState.transcript}\"",
                            color = Color.White,
                            fontSize = 12.sp,
                            modifier = Modifier.weight(1f)
                        )
                        if (audioState.isCashConfirmed) {
                            Text(
                                text = "✓ CASH CONFIRMED",
                                color = ColorNeonGreen,
                                fontSize = 10.sp,
                                fontWeight = FontWeight.Bold,
                                fontFamily = FontFamily.Monospace
                            )
                        }
                    }
                }
            }

            // Tactical Action Buttons
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                Button(
                    onClick = onVoiceDictateClicked,
                    colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF00373A)),
                    shape = RoundedCornerShape(6.dp),
                    border = BorderStroke(1.5.dp, ColorTacticalCyan),
                    modifier = Modifier.weight(1f).height(46.dp)
                ) {
                    Text(
                        "🎙️ Dictate Audio",
                        color = ColorTacticalCyan,
                        fontSize = 13.sp,
                        fontWeight = FontWeight.Bold,
                        fontFamily = FontFamily.Monospace
                    )
                }

                Button(
                    onClick = onToggleStreaming,
                    colors = ButtonDefaults.buttonColors(
                        containerColor = if (isStreaming) Color(0xFF690005) else Color(0xFF053900)
                    ),
                    shape = RoundedCornerShape(6.dp),
                    border = BorderStroke(1.5.dp, if (isStreaming) ColorEmergencyRed else ColorNeonGreen),
                    modifier = Modifier.weight(1f).height(46.dp)
                ) {
                    Text(
                        text = if (isStreaming) "⏹ Stop Stream" else "📶 Stream 10 FPS",
                        color = if (isStreaming) ColorEmergencyRed else ColorNeonGreen,
                        fontSize = 13.sp,
                        fontWeight = FontWeight.Bold,
                        fontFamily = FontFamily.Monospace
                    )
                }
            }
        }

        // Interactive Cash / UPI Confirmation Dialog
        if (audioState.promptTriggered) {
            AlertDialog(
                onDismissRequest = { },
                containerColor = ColorTacticalCard,
                title = {
                    Text(
                        text = "Transaction Verification Required",
                        color = Color.White,
                        fontWeight = FontWeight.Bold
                    )
                },
                text = {
                    Column {
                        Text(
                            text = "The audio input lacked explicit \"cash\" confirmation.",
                            color = ColorTextMuted,
                            fontSize = 13.sp
                        )
                        Spacer(modifier = Modifier.height(6.dp))
                        Text(
                            text = "Was this transaction received in Cash or UPI?",
                            color = ColorTacticalCyan,
                            fontSize = 15.sp,
                            fontWeight = FontWeight.SemiBold
                        )
                    }
                },
                confirmButton = {
                    Button(
                        onClick = { onResolveCashPrompt("CASH") },
                        colors = ButtonDefaults.buttonColors(containerColor = ColorNeonGreen),
                        shape = RoundedCornerShape(4.dp)
                    ) {
                        Text("Cash (नकद)", color = Color.Black, fontWeight = FontWeight.Bold)
                    }
                },
                dismissButton = {
                    OutlinedButton(
                        onClick = { onResolveCashPrompt("UPI") },
                        border = BorderStroke(1.dp, ColorTacticalCyan),
                        shape = RoundedCornerShape(4.dp)
                    ) {
                        Text("UPI (ऑनलाइन)", color = ColorTacticalCyan, fontWeight = FontWeight.Bold)
                    }
                }
            )
        }

        // Quick Node Select Dialog
        if (showNodeDialog) {
            val nodes = listOf("N-101", "N-102", "N-103", "N-104", "N-105", "N-106", "N-107", "N-108", "N-201", "N-203", "N-204", "N-205")
            AlertDialog(
                onDismissRequest = { showNodeDialog = false },
                containerColor = ColorTacticalCard,
                title = { Text("Select Floor Node Location", color = Color.White, fontFamily = FontFamily.Monospace) },
                text = {
                    Column {
                        nodes.chunked(3).forEach { row ->
                            Row(
                                modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp),
                                horizontalArrangement = Arrangement.spacedBy(8.dp)
                            ) {
                                row.forEach { n ->
                                    Button(
                                        onClick = {
                                            onNodeIdChanged(n)
                                            showNodeDialog = false
                                        },
                                        colors = ButtonDefaults.buttonColors(
                                            containerColor = if (n == currentNodeId) Color(0xFF004F53) else ColorTacticalVoid
                                        ),
                                        shape = RoundedCornerShape(4.dp),
                                        border = BorderStroke(1.dp, if (n == currentNodeId) ColorTacticalCyan else ColorMutedBorder),
                                        modifier = Modifier.weight(1f)
                                    ) {
                                        Text(n, fontSize = 11.sp, color = Color.White, fontFamily = FontFamily.Monospace)
                                    }
                                }
                            }
                        }
                    }
                },
                confirmButton = {
                    TextButton(onClick = { showNodeDialog = false }) { Text("CLOSE", color = ColorTacticalCyan) }
                }
            )
        }
    }
}

@Composable
fun TacticalStatBadge(label: String, value: String, color: Color, isAlert: Boolean = false, modifier: Modifier = Modifier) {
    Surface(
        shape = RoundedCornerShape(6.dp),
        color = ColorTacticalCard,
        border = BorderStroke(1.dp, if (isAlert) ColorEmergencyRed else ColorMutedBorder),
        modifier = modifier
    ) {
        Column(
            modifier = Modifier.padding(vertical = 6.dp, horizontal = 6.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Text(
                text = label,
                color = ColorTextMuted,
                fontSize = 8.5.sp,
                fontWeight = FontWeight.Bold,
                fontFamily = FontFamily.Monospace
            )
            Spacer(modifier = Modifier.height(2.dp))
            Text(
                text = value,
                color = color,
                fontSize = 14.sp,
                fontWeight = FontWeight.ExtraBold,
                fontFamily = FontFamily.Monospace
            )
        }
    }
}
