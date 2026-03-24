import time
from funasr import AutoModel

t = time.time()
m = AutoModel(model="iic/SenseVoiceSmall", device="cpu", disable_update=True, disable_log=True)
print(f"Model loaded in {time.time()-t:.1f}s")
