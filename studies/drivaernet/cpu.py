"""CPU execution of the four graph blocks of the pinned PaddleScience model."""
import numpy as np


def fused_edges(arch, net):
    """Fuse each pointwise affine map with max over its 40 neighbours.

    For a centre i and neighbour j, W=[U,V] maps [xj-xi,xi] to
    U xj + (V xi - U xi). A negative BatchNorm slope takes a minimum
    before normalization. LeakyReLU is monotone. Keep the published
    graph search, model weights, normalization, activations and head.
    """
    import paddle

    def graph(x, k):
        return x, arch.knn(x, k=k).numpy()[0]

    def block(layer):
        weight = layer[0].weight[:, :, 0, 0]
        bn, activation = layer[1], layer[2]
        sign = np.where(bn.weight.numpy()<0, -1, 1).astype(np.float32)

        def apply(args):
            x, idx = args
            half = x.shape[1]
            u = (weight[:, :half] @ x[0]).numpy().T.copy()
            v = (weight[:, half:] @ x[0]).numpy().T.copy()
            centre = v - u
            u *= sign
            pooled = np.empty_like(u)
            for start in range(0, len(idx), 64):
                s = slice(start, start+64)
                pooled[s] = u[idx[s]].max(axis=1)
            values = (pooled*sign + centre).T.copy()
            return activation(bn(paddle.to_tensor(values[None,:,:,None])))
        return apply

    arch.get_graph_feature = graph
    for layer in (net.conv1, net.conv2, net.conv3, net.conv4):
        layer.forward = block(layer)
