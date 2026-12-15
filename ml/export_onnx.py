import numpy as np
import onnxruntime as ort
import torch

from .train import load, out


def session():
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    return ort.InferenceSession(
        str(out / "packetgaze.onnx"), opts, providers=["CPUExecutionProvider"]
    )


@torch.no_grad()
def export():
    net = load("residual")
    x = np.load(out / "sets.npz")["test"]
    torch.onnx.export(
        net,
        torch.from_numpy(x[:2]),
        str(out / "packetgaze.onnx"),
        input_names=["x"],
        output_names=["y"],
        dynamic_axes={"x": {0: "batch"}, "y": {0: "batch"}},
        opset_version=17,
        dynamo=False,
    )
    s = session()
    for b in [1, 16, 64, 256, len(x)]:
        y = s.run(None, {"x": x[:b]})[0]
        np.testing.assert_allclose(
            y, net(torch.from_numpy(x[:b])).numpy(), rtol=0, atol=1e-5
        )
    print("Parity passed")


if __name__ == "__main__":
    export()
