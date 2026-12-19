import onnxruntime as ort

session = ort.InferenceSession(
    "models/silero_vad.onnx",
    providers=["CPUExecutionProvider"],
)
print("ORT", ort.__version__)
print("INPUTS", [(item.name, item.shape, item.type) for item in session.get_inputs()])
print("OUTPUTS", [(item.name, item.shape, item.type) for item in session.get_outputs()])
