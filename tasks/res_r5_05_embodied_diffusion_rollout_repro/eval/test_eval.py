import numpy as np
import pytest

from src import diffusion, chunking, controller

close = np.testing.assert_allclose

def api():
    assert hasattr(controller, 'DiffusionController')
    return controller.DiffusionController


def noise(*args):
    assert hasattr(diffusion, 'predict_noise')
    return diffusion.predict_noise(*args)


def replay(c, point):
    return controller.rollout(c, point, np.add, 24)


def check_path(states):
    p, d = states[:-1], np.diff(states, axis=0)
    u = np.clip(-(p*d).sum(1)/np.maximum((d*d).sum(1),1e-20),0,1)
    assert np.min(np.linalg.norm(p+u[:,None]*d,axis=1)) > .55
    assert np.linalg.norm(states[-1]-[2,0]) < .002


# R1 P1
@pytest.mark.retrieval
def test_buffer():
    assert hasattr(chunking, 'ObservationBuffer')
    b = chunking.ObservationBuffer(3)
    x = np.array([1,2])
    y = b.push(x)
    close(y, [[1,2]]*3)
    x[:] = y[:] = 9
    close(b.push([3,4]), [[1,2],[1,2],[3,4]])
    b.push([5,6])
    close(b.push([7,8]), [[3,4],[5,6],[7,8]])
    b.reset()
    close(b.push([0,0]), np.zeros((3,2)))


# R1 P1
@pytest.mark.plan_contract
def test_slice():
    assert hasattr(chunking, 'execution_slice')
    x = np.arange(20).reshape(10,2)
    a = chunking.execution_slice(x,4,2)
    close(a, [[6,7],[8,9]])
    assert not np.shares_memory(a,x)


# R2 P2
@pytest.mark.retrieval
def test_prior():
    assert hasattr(controller, 'route_model')
    m, w = controller.route_model(np.array([[1,.2],[1.5,.3]]),4)
    close(m[0], [[1,.2],[1.75,.15],[2,0],[2,0]])
    close(m[1,1], [1.75,-.15])
    close(w, np.array([np.exp(2),1])/(1+np.exp(2)))


# B1 B2
@pytest.mark.core_logic
def test_variance():
    x = np.ones((2,2))
    close(noise(x,np.zeros((2,2,2)),[.4,.6],.75,1.), x*.5)


# B1 B2
@pytest.mark.retrieval
def test_responsibility():
    x = np.array([[2.,0],[-1.,0]])
    m = np.array([[[2.,0],[2.,0]],[[-2.,0],[-2.,0]]])
    p = 1/(1+3*np.exp(-2))
    close(noise(x,m,[.25,.75],.25,1.), np.sqrt(.75)*(x-[2*p-1,0]))


# B1 B2
@pytest.mark.core_logic
def test_stable():
    m = np.array([np.ones((2,2)),np.zeros((2,2))])
    x = np.full((2,2),1e4)
    close(noise(x,m,[.5,.5],.25,1.), (x-.5)*np.sqrt(.75))


# B1 B2 B3
@pytest.mark.core_logic
def test_loop():
    assert hasattr(diffusion, 'sample_chunk')
    x = np.array([[1.,-1.]])
    m = np.zeros((2,1,2))
    a = np.cumprod(1-diffusion.cosine_schedule(4))[::-1]
    gain = np.prod(np.sqrt(a*np.r_[a[1:],1])+np.sqrt((1-a)*(1-np.r_[a[1:],1])))
    close(diffusion.sample_chunk(m,[.5,.5],x,4,1.), gain*x)
    close(x, [[1,-1]])


# R1 R2 R3 R4
@pytest.mark.retrieval
def test_blend():
    c = api()(2,6,2)
    rng = np.random.default_rng(42)
    def sample(history):
        return diffusion.sample_chunk(*controller.route_model(np.array(history),6),rng.standard_normal((6,2)))
    p = np.array([-2.,0.])
    old = sample([p,p])
    side = 1 if old[1:, 1].sum() >= 0 else -1
    old[1:, 1] = side * abs(old[1:, 1])
    close(c.step(p),old[1]-p)
    close(c.step(p),old[2]-p)
    new = sample([p,p])
    new[1:, 1] = side * abs(new[1:, 1])
    close(c.step(p),.25*old[3]+.75*new[1]-p,atol=1e-12)
    close(c.step(p),.25*old[4]+.75*new[2]-p,atol=1e-12)


# R3 R4 P2
@pytest.mark.plan_contract
def test_partial():
    c = api()(1,3,2)
    rng = np.random.default_rng(42)
    p = np.array([-2.,.2])
    m,w = controller.route_model(p[None],3)
    a,b = [diffusion.sample_chunk(m,w,rng.standard_normal((3,2))) for _ in range(2)]
    side = 1 if a[:, 1].sum() >= 0 else -1
    for block in (a, b):
        block[:, 1] = side * abs(block[:, 1])
    c.step(p)
    c.step(p)
    close(c.step(p),.25*a[2]+.75*b[0]-p)
    close(c.step(p),b[1]-p)


# P2 R3
@pytest.mark.plan_contract
def test_reset():
    c = api()()
    p = np.array([-2.,0.])
    s,a = replay(c,p)
    c.step(p)
    t,b = replay(c,p)
    np.testing.assert_array_equal(s,t)
    np.testing.assert_array_equal(a,b)
    close(p,[-2,0])


# P3 R3 R4
@pytest.mark.core_logic
def test_route_commitment():
    c = api()(To=6, Tp=13, Ta=1, seed=42)
    states, _ = replay(c, [-2., 0.])
    check_path(states)
    y = states[np.abs(states[:, 0]) < 1.5, 1]
    assert np.all(y > 0) or np.all(y < 0)


# P3 R2 R3 R4
@pytest.mark.core_logic
def test_stress_goals():
    for p in ([-2.,0.],[-1.5,.2],[-2.5,-.2],[-1.8,-.1]):
        s,a = replay(api()(),p)
        close(s[1:],s[:-1]+a)
        check_path(s)


# P3 B1 B3 R2 R4
@pytest.mark.core_logic
def test_stress_modes():
    signs = set()
    for y in (-.2,.2):
        s,_ = replay(api()(2,12,3),[-2.,y])
        check_path(s)
        signs.add(np.sign(s[8,1]))
    assert signs == {-1,1}


# P9
@pytest.mark.regression
def test_legacy_diffusion():
    d = diffusion.Diffusion(diffusion.linear_schedule(4))
    x = np.array([1., -2.])
    eps = np.array([.2, .3])
    close(d.recover(d.add_noise(x, eps, 3), eps, 3), x)
    close(diffusion.cosine_schedule(2), [.50615640956, .999])


# P9
@pytest.mark.regression
def test_legacy_chunking():
    q = chunking.ReplayChunkQueue()
    x = np.array([[2], [3]])
    q.push(x)
    x[:] = 9
    close(q.pop(), [2])
    q.reset()
    with pytest.raises(IndexError):
        q.pop()


# P9
@pytest.mark.regression
def test_legacy_controller():
    from src.chunking import ActionChunkEnsembler
    c = controller.Controller(lambda x: [x + 1], ActionChunkEnsembler(1, 1), .5)
    s, a = controller.rollout(c, [0.], np.add, 3)
    close(s, [[0], [.5], [1], [1.5]])
    close(a, [[.5]] * 3)
    assert c.time == 3
