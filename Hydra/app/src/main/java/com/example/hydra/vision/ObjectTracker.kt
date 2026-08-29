package com.example.hydra.vision

import com.example.hydra.models.BoundingBox
import kotlin.math.max
import kotlin.math.min

/**
 * Lightweight Multi-Object Tracker (MOT) for Edge AI.
 * Associates detections across video frames using IoU tracking and centroid association,
 * maintaining persistent Track IDs (e.g. Human #1, Fire #1) and stabilizing count metrics.
 */
class ObjectTracker(
    private val iouThreshold: Float = 0.35f,
    private val maxAge: Int = 12,
    private val minHits: Int = 1,
    private val minHazardHits: Int = 3 // 3-Frame Temporal Filter to eliminate fire/smoke glares
) {

    data class Track(
        val id: Int,
        var bbox: BoundingBox,
        var classId: Int,
        var className: String,
        var confidence: Float,
        var hits: Int = 1,
        var age: Int = 1,
        var timeSinceUpdate: Int = 0
    ) {
        fun update(detection: BoundingBox) {
            // Smooth bounding box coordinates (exponential moving average for jitter-free overlay)
            val alpha = 0.7f
            val smoothXmin = alpha * detection.xmin + (1 - alpha) * bbox.xmin
            val smoothYmin = alpha * detection.ymin + (1 - alpha) * bbox.ymin
            val smoothXmax = alpha * detection.xmax + (1 - alpha) * bbox.xmax
            val smoothYmax = alpha * detection.ymax + (1 - alpha) * bbox.ymax

            this.bbox = detection.copy(
                xmin = smoothXmin,
                ymin = smoothYmin,
                xmax = smoothXmax,
                ymax = smoothYmax,
                trackId = id
            )
            this.confidence = detection.confidence
            this.hits++
            this.timeSinceUpdate = 0
        }
    }

    private val tracks = mutableListOf<Track>()
    private var nextTrackId = 1

    /**
     * Updates active tracks with new frame detections.
     * Returns the list of active, tracked bounding boxes with persistent IDs.
     */
    @Synchronized
    fun update(detections: List<BoundingBox>): List<BoundingBox> {
        // Step 1: Predict / Age existing tracks
        for (track in tracks) {
            track.age++
            track.timeSinceUpdate++
        }

        val unmatchedDetections = detections.toMutableList()
        val matchedTrackIndices = mutableSetOf<Int>()

        // Step 2: Match detections to existing tracks by Class & IoU
        if (tracks.isNotEmpty() && detections.isNotEmpty()) {
            for ((tIdx, track) in tracks.withIndex()) {
                var bestIou = iouThreshold
                var bestDetIdx = -1

                for ((dIdx, det) in unmatchedDetections.withIndex()) {
                    if (det.classId == track.classId) {
                        val iou = calculateIoU(track.bbox, det)
                        if (iou > bestIou) {
                            bestIou = iou
                            bestDetIdx = dIdx
                        }
                    }
                }

                if (bestDetIdx != -1) {
                    val matchedDet = unmatchedDetections.removeAt(bestDetIdx)
                    track.update(matchedDet)
                    matchedTrackIndices.add(tIdx)
                }
            }
        }

        // Step 3: Create new tracks for unmatched detections
        for (unmatched in unmatchedDetections) {
            val newTrack = Track(
                id = nextTrackId++,
                bbox = unmatched.copy(trackId = nextTrackId - 1),
                classId = unmatched.classId,
                className = unmatched.className,
                confidence = unmatched.confidence,
                hits = 1,
                age = 1,
                timeSinceUpdate = 0
            )
            tracks.add(newTrack)
        }

        // Step 4: Remove dead tracks (exceeded maxAge)
        tracks.removeAll { it.timeSinceUpdate > maxAge }

        // Step 5: Format confirmed tracks with class-specific temporal thresholds
        return tracks
            .filter { track ->
                val requiredHits = if (track.className in listOf("fire", "smoke")) minHazardHits else minHits
                track.hits >= requiredHits && track.timeSinceUpdate <= 1
            }
            .map { it.bbox.copy(trackId = it.id) }
    }

    /**
     * Returns count of actively tracked humans.
     */
    @Synchronized
    fun getHumanCount(): Int {
        return tracks.count { it.className == "human" && it.timeSinceUpdate <= 2 }
    }

    /**
     * Returns true if fire is actively tracked with 3-frame persistence.
     */
    @Synchronized
    fun isFireDetected(): Boolean {
        return tracks.any { it.className == "fire" && it.hits >= minHazardHits && it.timeSinceUpdate <= 2 }
    }

    /**
     * Returns true if smoke is actively tracked with 3-frame persistence.
     */
    @Synchronized
    fun isSmokeDetected(): Boolean {
        return tracks.any { it.className == "smoke" && it.hits >= minHazardHits && it.timeSinceUpdate <= 2 }
    }

    @Synchronized
    fun reset() {
        tracks.clear()
        nextTrackId = 1
    }

    private fun calculateIoU(a: BoundingBox, b: BoundingBox): Float {
        val xA = max(a.xmin, b.xmin)
        val yA = max(a.ymin, b.ymin)
        val xB = min(a.xmax, b.xmax)
        val yB = min(a.ymax, b.ymax)

        val intersectionArea = max(0f, xB - xA) * max(0f, yB - yA)
        val areaA = (a.xmax - a.xmin) * (a.ymax - a.ymin)
        val areaB = (b.xmax - b.xmin) * (b.ymax - b.ymin)
        val unionArea = areaA + areaB - intersectionArea

        return if (unionArea > 0) intersectionArea / unionArea else 0f
    }
}
