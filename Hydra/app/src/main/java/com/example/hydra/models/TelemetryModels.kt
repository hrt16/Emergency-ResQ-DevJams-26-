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
    @SerializedName("confidence") val confidence: Float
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
    @SerializedName("device_id") val deviceId: String = "mobile-node-01",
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
