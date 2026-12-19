# Third-party components

Selected Python sources from [lllyasviel/ToonDecompose](https://github.com/lllyasviel/ToonDecompose/tree/384a52e891bb92951f0bc384f4948bcab01c92b2) under [Apache 2.0](LICENSE.md), including its adapted [Princeton RAFT](https://github.com/princeton-vl/RAFT) code with the [BSD 3-Clause notice](raft/LICENSE.md). These files retain their own terms, separate from the collection MIT license.

Potato changes are marked in config.py (isolated sorted inputs and layer count), raft/api.py (restricted checkpoint loading), step_1_warmup_alpha.py (empty data guard), step_6_video.py (8-bit RGBA export). No demo images, website assets, upstream preview script or model weights are bundled. The runner obtains raft/models/raft-sintel.pth via Git at the pinned commit, compares the blob ID and caches it locally. The semantic path uses separate [torchvision weights](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.maskrcnn_resnet50_fpn_v2.html). Check applicable model and dataset terms for intended use.

[PyTorch CUDA build references](https://pytorch.org/get-started/previous-versions/) and [Blackwell support](https://pytorch.org/blog/pytorch-2-7/).
