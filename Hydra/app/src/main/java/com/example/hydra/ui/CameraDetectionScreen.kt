package com.example.hydra.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.hydra.models.AudioState
import com.example.hydra.models.BoundingBox

@Composable
fun CameraDetectionScreen(
    currentNodeId: String,
    onNodeIdChanged: (String) -> Unit,
    isConnected: Boolean,
    isStreaming: Boolean,
    onToggleStreaming: () -> Unit,
    detectedBoxes: List<BoundingBox>,
    audioState: AudioState,
    onVoiceDictateClicked: () -> Unit,
    onResolveCashPrompt: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    val fireCount = detectedBoxes.count { it.className == "fire" }
    val smokeCount = detectedBoxes.count { it.className == "smoke" }
    val humanCount = detectedBoxes.count { it.className == "human" }

    Box(
        modifier = modifier
            .fillMaxSize()
            .background(Color(0xFF0F172A))
    ) {
        // Camera Preview Area & Overlay Bounding Boxes
        Box(modifier = Modifier.fillMaxSize()) {
            // Simulated / Camera Canvas Area
            Canvas(modifier = Modifier.fillMaxSize()) {
                val canvasWidth = size.width
                val canvasHeight = size.height

                // Draw Detected Bounding Boxes
                detectedBoxes.forEach { box ->
                    val color = when (box.className) {
                        "fire" -> Color(0xFFEF4444) // Bright Red
                        "smoke" -> Color(0xFFF97316) // Amber / Orange
                        "human" -> Color(0xFF06B6D4) // Cyan
                        else -> Color(0xFF10B981) // Green
                    }

                    val left = box.xmin * canvasWidth
                    val top = box.ymin * canvasHeight
                    val width = (box.xmax - box.xmin) * canvasWidth
                    val height = (box.ymax - box.ymin) * canvasHeight

                    drawRect(
                        color = color,
                        topLeft = Offset(left, top),
                        size = Size(width, height),
                        style = Stroke(width = 4.dp.toPx())
                    )
                }
            }
        }

        // Top Status HUD
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp)
                .align(Alignment.TopCenter)
        ) {
            // Connection & Node Pill
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(Color(0xCC1E293B), RoundedCornerShape(12.dp))
                    .padding(12.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(
                        modifier = Modifier
                            .size(10.dp)
                            .background(
                                if (isConnected) Color(0xFF10B981) else Color(0xFFEF4444),
                                CircleShape
                            )
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    Text(
                        text = if (isConnected) "ONLINE" else "DISCONNECTED",
                        color = Color.White,
                        fontSize = 12.sp,
                        fontWeight = FontWeight.Bold
                    )
                }

                // Current Node Chip
                Surface(
                    shape = RoundedCornerShape(6.dp),
                    color = Color(0xFF334155)
                ) {
                    Text(
                        text = "NODE: $currentNodeId",
                        color = Color(0xFF38BDF8),
                        fontSize = 12.sp,
                        fontWeight = FontWeight.SemiBold,
                        modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp)
                    )
                }
            }

            Spacer(modifier = Modifier.height(8.dp))

            // Hazard Counters Bar
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                StatBadge(
                    label = "VICTIMS",
                    value = humanCount.toString(),
                    color = Color(0xFF06B6D4),
                    modifier = Modifier.weight(1f)
                )
                StatBadge(
                    label = "FIRE",
                    value = fireCount.toString(),
                    color = if (fireCount > 0) Color(0xFFEF4444) else Color(0xFF64748B),
                    modifier = Modifier.weight(1f)
                )
                StatBadge(
                    label = "SMOKE",
                    value = smokeCount.toString(),
                    color = if (smokeCount > 0) Color(0xFFF97316) else Color(0xFF64748B),
                    modifier = Modifier.weight(1f)
                )
            }
        }

        // Bottom Controls HUD
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp)
                .align(Alignment.BottomCenter)
        ) {
            // Audio Transcript display if available
            if (audioState.transcript.isNotEmpty()) {
                Surface(
                    shape = RoundedCornerShape(8.dp),
                    color = Color(0xDD020617),
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(bottom = 8.dp)
                ) {
                    Row(
                        modifier = Modifier.padding(10.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            text = "🎤 \"${audioState.transcript}\"",
                            color = Color(0xFFE2E8F0),
                            fontSize = 13.sp,
                            modifier = Modifier.weight(1f)
                        )
                        if (audioState.isCashConfirmed) {
                            Text(
                                text = "✓ CASH",
                                color = Color(0xFF10B981),
                                fontSize = 11.sp,
                                fontWeight = FontWeight.Bold
                            )
                        }
                    }
                }
            }

            // Action Buttons
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Button(
                    onClick = onVoiceDictateClicked,
                    colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF3B82F6)),
                    shape = RoundedCornerShape(10.dp),
                    modifier = Modifier.weight(1f)
                ) {
                    Text("Dictate Audio")
                }

                Button(
                    onClick = onToggleStreaming,
                    colors = ButtonDefaults.buttonColors(
                        containerColor = if (isStreaming) Color(0xFFEF4444) else Color(0xFF10B981)
                    ),
                    shape = RoundedCornerShape(10.dp),
                    modifier = Modifier.weight(1f)
                ) {
                    Text(if (isStreaming) "Stop Telemetry" else "Stream 500ms")
                }
            }
        }

        // Interactive Cash / UPI Confirmation Dialog (Enforcing Cash-Rule Logic)
        if (audioState.promptTriggered) {
            AlertDialog(
                onDismissRequest = { /* Force user choice */ },
                containerColor = Color(0xFF1E293B),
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
                            color = Color(0xFF94A3B8),
                            fontSize = 13.sp
                        )
                        Spacer(modifier = Modifier.height(6.dp))
                        Text(
                            text = "Was this transaction received in Cash or UPI?",
                            color = Color(0xFF38BDF8),
                            fontSize = 15.sp,
                            fontWeight = FontWeight.SemiBold
                        )
                    }
                },
                confirmButton = {
                    Button(
                        onClick = { onResolveCashPrompt("CASH") },
                        colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF10B981))
                    ) {
                        Text("Cash (नकद)")
                    }
                },
                dismissButton = {
                    OutlinedButton(
                        onClick = { onResolveCashPrompt("UPI") },
                        border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFF38BDF8))
                    ) {
                        Text("UPI (ऑनलाइन)", color = Color(0xFF38BDF8))
                    }
                }
            )
        }
    }
}

@Composable
fun StatBadge(label: String, value: String, color: Color, modifier: Modifier = Modifier) {
    Surface(
        shape = RoundedCornerShape(8.dp),
        color = Color(0xCC1E293B),
        modifier = modifier
    ) {
        Column(
            modifier = Modifier.padding(vertical = 8.dp, horizontal = 12.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Text(text = label, color = Color(0xFF94A3B8), fontSize = 10.sp, fontWeight = FontWeight.Bold)
            Text(text = value, color = color, fontSize = 18.sp, fontWeight = FontWeight.ExtraBold)
        }
    }
}
