package com.example.hydra.vision

import android.content.Context
import android.graphics.Bitmap
import android.util.Log
import com.example.hydra.models.BoundingBox
import org.tensorflow.lite.Interpreter
import java.io.FileInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.MappedByteBuffer
import java.nio.channels.FileChannel
import kotlin.math.max
import kotlin.math.min

class YoloDetector(private val context: Context, private val modelFileName: String = "yolo_emergency.tflite") {

    private val TAG = "YoloDetector"
    private var interpreter: Interpreter? = null
    private val inputSize = 640
    private val numClasses = 6
    private val labels = listOf("face", "safety_goggles", "safety_suit", "helmet", "fire", "smoke")
    private var confidenceThreshold = 0.25f // Lowered to 25% for high sensitivity
    private val iouThreshold = 0.45f

    init {
        loadModel()
    }

    private fun loadModel() {
        try {
            val modelBuffer = loadModelFile(modelFileName)
            try {
                val options = Interpreter.Options().apply {
                    setNumThreads(4)
                    setUseNNAPI(true)
                }
                interpreter = Interpreter(modelBuffer, options)
                Log.d(TAG, "Model $modelFileName loaded with NNAPI acceleration")
            } catch (nnapiException: Exception) {
                Log.w(TAG, "NNAPI acceleration failed ($nnapiException), falling back to CPU")
                val fallbackOptions = Interpreter.Options().apply {
                    setNumThreads(4)
                }
                interpreter = Interpreter(modelBuffer, fallbackOptions)
            }
            Log.d(TAG, "Model $modelFileName loaded successfully")
        } catch (e: Exception) {
            Log.e(TAG, "Failed to load model $modelFileName: ${e.message}")
            interpreter = null
        }
    }

    private fun loadModelFile(modelPath: String): MappedByteBuffer {
        val fileDescriptor = context.assets.openFd(modelPath)
        val inputStream = FileInputStream(fileDescriptor.fileDescriptor)
        val fileChannel = inputStream.channel
        val startOffset = fileDescriptor.startOffset
        val declaredLength = fileDescriptor.declaredLength
        return fileChannel.map(FileChannel.MapMode.READ_ONLY, startOffset, declaredLength)
    }

    fun isReady(): Boolean = interpreter != null

    /**
     * Executes real-time YOLO detection on an incoming camera frame bitmap.
     */
    fun detect(bitmap: Bitmap): List<BoundingBox> {
        val currentInterpreter = interpreter ?: return emptyList()

        val startTime = System.currentTimeMillis()
        val resizedBitmap = Bitmap.createScaledBitmap(bitmap, inputSize, inputSize, true)
        val byteBuffer = convertBitmapToByteBuffer(resizedBitmap)

        val outputTensor = currentInterpreter.getOutputTensor(0)
        val shape = outputTensor.shape() // e.g. [1, 7, 8400] or [1, 8400, 7]

        val results = try {
            if (shape.size == 3 && shape[1] == 8400 && shape[2] == 4 + numClasses) {
                // Shape [1, 8400, 7]
                val outputArray = Array(1) { Array(8400) { FloatArray(4 + numClasses) } }
                currentInterpreter.run(byteBuffer, outputArray)
                postProcessChannelsLast(outputArray[0])
            } else {
                // Shape [1, 7, 8400]
                val outputArray = Array(1) { Array(4 + numClasses) { FloatArray(8400) } }
                currentInterpreter.run(byteBuffer, outputArray)
                postProcessChannelsFirst(outputArray[0])
            }
        } catch (e: Exception) {
            Log.e(TAG, "Inference error: ${e.message}")
            emptyList()
        }

        val endTime = System.currentTimeMillis()
        Log.v(TAG, "Detection took ${endTime - startTime}ms. Found ${results.size} objects")
        return results
    }

    private fun convertBitmapToByteBuffer(bitmap: Bitmap): ByteBuffer {
        val byteBuffer = ByteBuffer.allocateDirect(1 * inputSize * inputSize * 3 * 4)
        byteBuffer.order(ByteOrder.nativeOrder())
        val intValues = IntArray(inputSize * inputSize)
        bitmap.getPixels(intValues, 0, bitmap.width, 0, 0, bitmap.width, bitmap.height)

        var pixel = 0
        for (i in 0 until inputSize) {
            for (j in 0 until inputSize) {
                val value = intValues[pixel++]
                // Normalize RGB [0.0, 1.0]
                byteBuffer.putFloat(((value shr 16) and 0xFF) / 255.0f)
                byteBuffer.putFloat(((value shr 8) and 0xFF) / 255.0f)
                byteBuffer.putFloat((value and 0xFF) / 255.0f)
            }
        }
        return byteBuffer
    }

    private fun postProcessChannelsFirst(output: Array<FloatArray>): List<BoundingBox> {
        val candidateBoxes = mutableListOf<BoundingBox>()
        val numProposals = output[0].size

        for (i in 0 until numProposals) {
            val cx = output[0][i]
            val cy = output[1][i]
            val w = output[2][i]
            val h = output[3][i]

            var maxScore = 0f
            var maxClassId = -1
            for (c in 0 until numClasses) {
                val score = output[4 + c][i]
                if (score > maxScore) {
                    maxScore = score
                    maxClassId = c
                }
            }

            if (maxScore >= confidenceThreshold && maxClassId != -1) {
                val xmin = max(0f, (cx - w / 2f) / inputSize)
                val ymin = max(0f, (cy - h / 2f) / inputSize)
                val xmax = min(1f, (cx + w / 2f) / inputSize)
                val ymax = min(1f, (cy + h / 2f) / inputSize)

                candidateBoxes.add(
                    BoundingBox(
                        xmin = xmin,
                        ymin = ymin,
                        xmax = xmax,
                        ymax = ymax,
                        classId = maxClassId,
                        className = labels[maxClassId],
                        confidence = maxScore
                    )
                )
            }
        }

        return applyNMS(candidateBoxes)
    }

    private fun postProcessChannelsLast(output: Array<FloatArray>): List<BoundingBox> {
        val candidateBoxes = mutableListOf<BoundingBox>()
        val numProposals = output.size

        for (i in 0 until numProposals) {
            val cx = output[i][0]
            val cy = output[i][1]
            val w = output[i][2]
            val h = output[i][3]

            var maxScore = 0f
            var maxClassId = -1
            for (c in 0 until numClasses) {
                val score = output[i][4 + c]
                if (score > maxScore) {
                    maxScore = score
                    maxClassId = c
                }
            }

            if (maxScore >= confidenceThreshold && maxClassId != -1) {
                val xmin = max(0f, (cx - w / 2f) / inputSize)
                val ymin = max(0f, (cy - h / 2f) / inputSize)
                val xmax = min(1f, (cx + w / 2f) / inputSize)
                val ymax = min(1f, (cy + h / 2f) / inputSize)

                candidateBoxes.add(
                    BoundingBox(
                        xmin = xmin,
                        ymin = ymin,
                        xmax = xmax,
                        ymax = ymax,
                        classId = maxClassId,
                        className = labels[maxClassId],
                        confidence = maxScore
                    )
                )
            }
        }

        return applyNMS(candidateBoxes)
    }

    private fun applyNMS(boxes: List<BoundingBox>): List<BoundingBox> {
        val sorted = boxes.sortedByDescending { it.confidence }.toMutableList()
        val selected = mutableListOf<BoundingBox>()

        while (sorted.isNotEmpty()) {
            val current = sorted.removeAt(0)
            selected.add(current)

            val iterator = sorted.iterator()
            while (iterator.hasNext()) {
                val next = iterator.next()
                if (next.classId == current.classId && calculateIoU(current, next) > iouThreshold) {
                    iterator.remove()
                }
            }
        }

        return selected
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

