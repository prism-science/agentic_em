#!/usr/bin/env bash
# F7: each installed GPU tool runs a trivial command in the run sandbox (through `pod`) and sees the GPU.
pod run 'set +e
echo "== python"; python3 -c "import numpy, matplotlib, mrcfile, cryosparc; print(\"numpy\", numpy.__version__, \"mpl\", matplotlib.__version__, \"cryosparc-tools\", cryosparc.__version__)"
echo "== topaz";   topaz --version 2>&1 | tail -1; /mnt/diffuse-shared/agentic_EM/EXPT_1/tools/envs/topaz/bin/python -c "import torch; print(\"torch\", torch.__version__, \"cuda\", torch.cuda.is_available(), torch.cuda.device_count(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"\"); x=torch.randn(4096,4096,device=\"cuda\"); print(\"matmul ok\", float((x@x).sum())!=0)" 2>&1 | tail -2
echo "== cryodrgn"; cryodrgn --version 2>&1 | tail -1; /mnt/diffuse-shared/agentic_EM/EXPT_1/tools/envs/cryodrgn/bin/python -c "import torch; print(\"cuda\", torch.cuda.is_available(), torch.cuda.device_count())" 2>&1 | tail -1
echo "== cryolo"; /mnt/diffuse-shared/agentic_EM/EXPT_1/tools/envs/cryolo/bin/python -c "import tensorflow as tf; print(\"tf\", tf.__version__, \"gpu\", tf.test.is_gpu_available()); import numpy as np; a=tf.constant(np.ones((1024,1024),\"float32\")); s=tf.Session(); print(\"tf matmul\", s.run(tf.reduce_sum(tf.matmul(a,a))))" 2>&1 | grep -vE "^\s*$|W tensorflow|I tensorflow|Warning|warn" | tail -4
echo "== locscale"; locscale --help 2>&1 | head -2; /mnt/diffuse-shared/agentic_EM/EXPT_1/tools/envs/locscale/bin/python -c "import torch; print(\"cuda\", torch.cuda.is_available())" 2>&1 | tail -1
echo "== relion"; relion_refine --version 2>&1 | head -3; head -3 $(command -v relion_refine) | cut -c1-150; relion_refine --help 2>&1 | grep -iE "gpu" | head -2
echo "== nvidia-smi"; nvidia-smi --query-gpu=index,name,memory.used --format=csv,noheader'
