package com.example.hydra.models

import com.google.gson.annotations.SerializedName
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone

data class BoundingBox(
    @SerializedName("xmin") val xmin: Float,
    @SerializedName("ymin") val ymin: Float,
    @SerializedName("xmax") val xmax: Float,
    @SerializedName("ymax") val ymax: Float,
    @SerializedName("class_id") val classId: Int,
    @SerializedName("class_name") val className: String,
    @SerializedName("confidence") val confidence: Float,
    @SerializedName("track_id") val trackId: Int = -1
)

data class DetectionItem(
    @SerializedName("class") val className: String,
    @SerializedName("confidence") val confidence: Float,
    @SerializedName("bbox") val bbox: List<Float>,
    @SerializedName("track_id") val trackId: Int = -1
)

data class EdgeMetrics(
    @SerializedName("human_count") val humanCount: Int = 0,
    @SerializedName("fire_detected") val fireDetected: Boolean = false,
    @SerializedName("smoke_detected") val smokeDetected: Boolean = false
)

data class EdgeTelemetryPayload(
    @SerializedName("node_id") val nodeId: String = "hydra_edge_01",
    @SerializedName("timestamp") val timestamp: Long = System.currentTimeMillis() / 1000,
    @SerializedName("zone_id") val zoneId: String = "Floor_1_Storefront",
    @SerializedName("metrics") val metrics: EdgeMetrics = EdgeMetrics(),
    @SerializedName("detections") val detections: List<DetectionItem> = emptyList(),
    @SerializedName("audio_state") val audioState: AudioState = AudioState(),
    @SerializedName("gps") val gps: GPSData? = null,
    @SerializedName("imu") val imu: IMUData = IMUData(),
    @SerializedName("frame_base64") val frameBase64: String? = null,
    @SerializedName("image_base64") val imageBase64: String? = null
)

data class EvacuationDirective(
    @SerializedName("warning_level") val warningLevel: String = "ALL_CLEAR", // RED_ALERT, YELLOW_ALERT, ALL_CLEAR
    @SerializedName("rescue_path") val rescuePath: List<String> = emptyList(),
    @SerializedName("actionable_instructions") val actionableInstructions: String = "All zones clear. Stand by for emergency updates.",
    @SerializedName("trapped_occupants_count") val trappedOccupantsCount: Int = 0,
    @SerializedName("destination_exit") val destinationExit: String = "",
    @SerializedName("timestamp") val timestamp: Long = System.currentTimeMillis() / 1000
)

data class AudioState(
    @SerializedName("transcript") val transcript: String = "",
    @SerializedName("is_cash_confirmed") val isCashConfirmed: Boolean = false,
    @SerializedName("prompt_triggered") val promptTriggered: Boolean = false,
    @SerializedName("payment_mode") val paymentMode: String = "UNSPECIFIED" // "CASH", "UPI", "UNSPECIFIED"
)

data class GPSData(
    @SerializedName("latitude") val latitude: Double,
    @SerializedName("longitude") val longitude: Double,
    @SerializedName("accuracy_m") val accuracyM: Float? = null
)

data class IMUData(
    @SerializedName("accel_x") val accelX: Float = 0f,
    @SerializedName("accel_y") val accelY: Float = 0f,
    @SerializedName("accel_z") val accelZ: Float = 9.8f,
    @SerializedName("speed_m_s") val speedMs: Float = 0f
)

data class TelemetryFrame(
    @SerializedName("device_id") val deviceId: String = "hydra_edge_01",
    @SerializedName("node_id") val nodeId: String = "N-104",
    @SerializedName("person_detected") val personDetected: Boolean = false,
    @SerializedName("person_count") val personCount: Int = 0,
    @SerializedName("fire_detected") val fireDetected: Boolean = false,
    @SerializedName("smoke_detected") val smokeDetected: Boolean = false,
    @SerializedName("fall_detected") val fallDetected: Boolean = false,
    @SerializedName("fall_confidence") val fallConfidence: Float? = null,
    @SerializedName("motion_speed") val motionSpeed: Float? = null,
    @SerializedName("camera_labels") val cameraLabels: List<String> = emptyList(),
    @SerializedName("detection_confidence") val detectionConfidence: Float? = null,
    @SerializedName("bounding_boxes") val boundingBoxes: List<BoundingBox> = emptyList(),
    @SerializedName("audio_state") val audioState: AudioState = AudioState(),
    @SerializedName("gps") val gps: GPSData? = null,
    @SerializedName("imu") val imu: IMUData = IMUData(),
    @SerializedName("frame_base64") val frameBase64: String? = null,
    @SerializedName("image_base64") val imageBase64: String? = null,
    @SerializedName("timestamp") val timestamp: String = getIsoTimestamp()
) {
    companion object {
        fun getIsoTimestamp(): String {
            val sdf = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'", Locale.US)
            sdf.timeZone = TimeZone.getTimeZone("UTC")
            return sdf.format(Date())
        }
    }
}
