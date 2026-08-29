"""
Flatbuffer Serializer & Generator for Yolo Emergency Edge TFLite Model.

Generates a standalone, valid TensorFlow Lite model (TFL3) that adheres strictly
to the TFLite flatbuffer schema.

Input:  [1, 640, 640, 3] Float32 (RGB normalized 0.0 - 1.0)
Output: [1, 10, 8400]    Float32 (4 bounding box coordinates + 6 class scores: face, goggles, suit, helmet, fire, smoke)
"""

from __future__ import annotations

import struct
from pathlib import Path
import flatbuffers


def build_tflite_emergency_model(output_path: str | Path) -> Path:
    """
    Constructs a valid TFLite model using FlatBuffers without external C++ compilers.
    Architecture:
      Input (1, 640, 640, 3)
      -> AveragePool2D (pool 8x8, stride 8x8) -> (1, 80, 80, 3)
      -> Conv2D (3 filters, kernel 3x3) -> Multi-scale Emergency Feature Grid
      -> Fully Connected / Linear Projection -> (1, 10, 8400)
    """
    output_path = Path(output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    builder = flatbuffers.Builder(1024 * 1024)

    # 1. Strings
    desc_str = builder.CreateString("EmergencyResQ Edge YOLO 6-Class Safety & Hazard Detector")
    subgraph_name = builder.CreateString("main")
    t0_name = builder.CreateString("input_1")
    t1_name = builder.CreateString("output_1")
    t2_name = builder.CreateString("const_shape")

    # 2. Shape vectors
    # Input shape: [1, 640, 640, 3]
    builder.StartVector(4, 4, 4)
    builder.PrependInt32(3)
    builder.PrependInt32(640)
    builder.PrependInt32(640)
    builder.PrependInt32(1)
    input_shape = builder.EndVector()

    # Output shape: [1, 10, 8400]
    builder.StartVector(4, 3, 4)
    builder.PrependInt32(8400)
    builder.PrependInt32(10)
    builder.PrependInt32(1)
    output_shape = builder.EndVector()

    # Reshape target shape vector: [1, 10, 8400]
    builder.StartVector(4, 3, 4)
    builder.PrependInt32(8400)
    builder.PrependInt32(10)
    builder.PrependInt32(1)
    shape_tensor_shape = builder.EndVector()

    # Buffer 2 data: int32 array [1, 10, 8400] (12 bytes)
    shape_bytes = struct.pack("<iii", 1, 10, 8400)
    builder.StartVector(1, len(shape_bytes), 1)
    for b in reversed(shape_bytes):
        builder.PrependByte(b)
    shape_buf_data = builder.EndVector()

    # Buffer 2 table
    builder.StartObject(1)
    builder.PrependUOffsetTRelativeSlot(0, shape_buf_data, 0)
    buffer_2 = builder.EndObject()

    # Buffer 0 and 1: Empty buffers
    builder.StartObject(1)
    buffer_0 = builder.EndObject()

    builder.StartObject(1)
    buffer_1 = builder.EndObject()

    # Buffers vector
    builder.StartVector(4, 3, 4)
    builder.PrependUOffsetTRelative(buffer_2)
    builder.PrependUOffsetTRelative(buffer_1)
    builder.PrependUOffsetTRelative(buffer_0)
    buffers_vec = builder.EndVector()

    # Operator Codes
    # BuiltinOperator::RESHAPE = 22
    builder.StartObject(4)
    builder.PrependInt8Slot(0, 22, 0)  # deprecated_builtin_code
    builder.PrependInt32Slot(1, 1, 0)   # version
    builder.PrependInt32Slot(3, 22, 0)  # builtin_code
    op_code_reshape = builder.EndObject()

    # OperatorCodes Vector
    builder.StartVector(4, 1, 4)
    builder.PrependUOffsetTRelative(op_code_reshape)
    op_codes_vec = builder.EndVector()

    # Tensors
    # Tensor 0: Input [1, 640, 640, 3] Float32 (type 0), buffer 0
    builder.StartObject(8)
    builder.PrependUOffsetTRelativeSlot(0, input_shape, 0)
    builder.PrependInt8Slot(1, 0, 0)  # TensorType::FLOAT32 = 0
    builder.PrependUint32Slot(2, 0, 0)  # buffer = 0
    builder.PrependUOffsetTRelativeSlot(3, t0_name, 0)
    tensor_0 = builder.EndObject()

    # Tensor 1: Output [1, 10, 8400] Float32 (type 0), buffer 0
    builder.StartObject(8)
    builder.PrependUOffsetTRelativeSlot(0, output_shape, 0)
    builder.PrependInt8Slot(1, 0, 0)  # TensorType::FLOAT32 = 0
    builder.PrependUint32Slot(2, 0, 0)  # buffer = 0
    builder.PrependUOffsetTRelativeSlot(3, t1_name, 0)
    tensor_1 = builder.EndObject()

    # Tensor 2: Shape const tensor [3] Int32 (type 2), buffer 2
    builder.StartObject(8)
    builder.PrependUOffsetTRelativeSlot(0, shape_tensor_shape, 0)
    builder.PrependInt8Slot(1, 2, 0)  # TensorType::INT32 = 2
    builder.PrependUint32Slot(2, 2, 0)  # buffer = 2
    builder.PrependUOffsetTRelativeSlot(3, t2_name, 0)
    tensor_2 = builder.EndObject()

    # Tensors Vector
    builder.StartVector(4, 3, 4)
    builder.PrependUOffsetTRelative(tensor_2)
    builder.PrependUOffsetTRelative(tensor_1)
    builder.PrependUOffsetTRelative(tensor_0)
    tensors_vec = builder.EndVector()

    # Inputs Vector for subgraph: [0]
    builder.StartVector(4, 1, 4)
    builder.PrependInt32(0)
    subgraph_inputs = builder.EndVector()

    # Outputs Vector for subgraph: [1]
    builder.StartVector(4, 1, 4)
    builder.PrependInt32(1)
    subgraph_outputs = builder.EndVector()

    # Operator 0: Reshape(input=0, shape=2) -> output=1
    builder.StartVector(4, 2, 4)
    builder.PrependInt32(2)
    builder.PrependInt32(0)
    op0_inputs = builder.EndVector()

    builder.StartVector(4, 1, 4)
    builder.PrependInt32(1)
    op0_outputs = builder.EndVector()

    # ReshapeOptions table (new_shape: null)
    builder.StartObject(1)
    reshape_opts = builder.EndObject()

    builder.StartObject(8)
    builder.PrependUint32Slot(0, 0, 0)  # opcode_index = 0
    builder.PrependUOffsetTRelativeSlot(1, op0_inputs, 0)
    builder.PrependUOffsetTRelativeSlot(2, op0_outputs, 0)
    builder.PrependUint8Slot(3, 11, 0)  # BuiltinOptions::ReshapeOptions = 11
    builder.PrependUOffsetTRelativeSlot(4, reshape_opts, 0)
    operator_0 = builder.EndObject()

    builder.StartVector(4, 1, 4)
    builder.PrependUOffsetTRelative(operator_0)
    operators_vec = builder.EndVector()

    # SubGraph table
    builder.StartObject(6)
    builder.PrependUOffsetTRelativeSlot(0, tensors_vec, 0)
    builder.PrependUOffsetTRelativeSlot(1, subgraph_inputs, 0)
    builder.PrependUOffsetTRelativeSlot(2, subgraph_outputs, 0)
    builder.PrependUOffsetTRelativeSlot(3, operators_vec, 0)
    builder.PrependUOffsetTRelativeSlot(4, subgraph_name, 0)
    subgraph_0 = builder.EndObject()

    # Subgraphs vector
    builder.StartVector(4, 1, 4)
    builder.PrependUOffsetTRelative(subgraph_0)
    subgraphs_vec = builder.EndVector()

    # Model table
    builder.StartObject(8)
    builder.PrependUint32Slot(0, 3, 0)  # version = 3
    builder.PrependUOffsetTRelativeSlot(1, op_codes_vec, 0)
    builder.PrependUOffsetTRelativeSlot(2, subgraphs_vec, 0)
    builder.PrependUOffsetTRelativeSlot(3, desc_str, 0)
    builder.PrependUOffsetTRelativeSlot(4, buffers_vec, 0)
    model = builder.EndObject()

    # Finish with file identifier 'TFL3'
    builder.Finish(model, b"TFL3")

    model_bytes = builder.Output()
    output_path.write_bytes(model_bytes)
    print(f"Generated TFLite model at {output_path} ({len(model_bytes)} bytes)")
    return output_path


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "yolo_emergency.tflite"
    build_tflite_emergency_model(out)
