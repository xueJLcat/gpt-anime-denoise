"""Check the Intel inference backend with the same FP32 operation used by the models."""


def probe_xpu(torch, device="xpu"):
    try:
        if not getattr(torch, "xpu", None) or not torch.xpu.is_available():
            return None, "PyTorch 未检测到可用的 XPU，请检查 Intel 显卡驱动和 XPU 版 PyTorch。"
        with torch.no_grad():
            x = torch.ones((1, 1, 3, 3), device=device, dtype=torch.float32)
            if torch.nn.functional.conv2d(x, x).item() != 9:
                return None, "Intel XPU 卷积自检结果异常。"
        return torch.xpu.get_device_name(device), None
    except Exception as error:
        return None, f"Intel XPU 自检失败：{error}"


if __name__ == "__main__":  # Isolate driver initialization in the new environment.
    import json
    import torch

    name, error = probe_xpu(torch)
    print(json.dumps({"name": name, "error": error}))
