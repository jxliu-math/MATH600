"""Isolated acceptance data. No real learning history or real bibliographic claims."""
from pathlib import Path
import library as lib
import teaching

def example(doc='shared',p='one',other='two',tool=None,refs=None):
    plan=dict(type='plan',id='seminar',problem=p,doc=doc,preread=True,title='投影与不等式 · 模拟大课',
              goal='从正交分解推导不等式，并辨认等号成立的条件。',scope='有限维实内积空间',
              prerequisites='向量、内积与范数',dependencies='正交分解 → 平方非负 → 范数估计',
              categories='核心证明与等号条件，投影作为工具',criteria='能独立推出两个估计并处理零向量情形。',
              lessons=['正交分解与内积估计','三角不等式与等号条件'],budget=200,papers=refs or [])
    first=dict(type='session',course='seminar',seq=1,title=plan['lessons'][0],minutes=95,locator='模拟讲义 §1 · 正交残差',
        papers=refs or [],sections={
        '原文结论':r'实内积空间中，$|\langle x,y\rangle|\leq \|x\|\|y\|$。',
        '自己的推导':r'''令 $y\ne0$。考虑到直线 $\mathbb R y$ 的距离。
$$
\min_{t\in\mathbb R}\|x-ty\|^2
= \|x\|^2-\frac{\langle x,y\rangle^2}{\|y\|^2}\ge0.
$$''',
        '未验证猜想':'无。','讨论成果':'**等号条件**与残差为零等价。若第二个向量为零，两端都为零。','知识缺口':'未讨论一般闭子空间的投影。'})
    second=dict(type='session',course='seminar',seq=2,title=plan['lessons'][1],minutes=90,locator='模拟讲义 §2 · 展开平方',
        sections={'原文结论':r'$\|x+y\|\le \|x\|+\|y\|$。',
        '自己的推导':r'展开 $\|x+y\|^2$，用内积估计控制交叉项 $2\langle x,y\rangle$。',
        '未验证猜想':'无。','讨论成果':'同向非零向量或至少一个零向量取等。反向非零向量不取等。','知识缺口':'一般赋范空间的等号条件不在本课范围。'})
    review=dict(type='review',course='seminar',accepted=True,verdict='模拟验收达标，已检查两个证明与边界情形。',
        locator='模拟讲义 §1–2 · 复习提纲',sections={
        '历史与背景':'验收用自编练习，只演示归档。此处不作历史归属或真实评级。',
        '定义与假设':r'实内积空间中 $\|x\|=\sqrt{\langle x,x\rangle}$。',
        '核心结论':r'''**内积估计**给出范数的三角不等式。
$$
\begin{aligned}
\|x+y\|^2 &= \|x\|^2+2\langle x,y\rangle+\|y\|^2\\
&\le (\|x\|+\|y\|)^2.
\end{aligned}
$$''',
        '证明框架':'1. 最小化到直线的距离。\n2. 用最小值非负得到内积估计。\n3. 展开和向量的平方范数。',
        '关键方法':'将不等式改写为正交残差的平方非负。',
        '讨论与推导':'线性相关足以让内积绝对值达到上界，但三角不等式取等还要检查方向。',
        '未验证猜想':'无。','知识缺口':'闭子空间上的最佳逼近尚未研究。'},
        assessments=[dict(problem=p,coverage='充分覆盖',scope='实内积估计与等号条件',evidence='小课 1 · 平方残差推导及零向量讨论',gaps='复内积情形在范围外。'),
                     dict(problem=other,coverage='充分覆盖',scope='内积范数的三角不等式',evidence='小课 2 · 独立推导及取等判据',gaps='一般范数在范围外。',confirmed=True)])
    if tool:
        review['assessments'].append(dict(problem=tool,coverage='部分覆盖',scope='只用到一维直线投影',
            evidence='小课 1 · 最小化一元二次式',gaps='未证明一般闭子空间的投影定理。'))
    review.update(retention_confirmed=True,retention='模拟整理：保留投影推导与取等反例，详细计算见两节小课。',quick={
        '核心问题':'在实内积空间里，怎样用两个向量的长度控制内积？为什么从内积估计走到三角不等式，等号条件会变严？',
        '结论与条件':r'''对任意实内积空间中的 $x,y$，
$$|\langle x,y\rangle|\le \|x\|\,\|y\|$$
$$\|x+y\|\le \|x\|+\|y\|.$$
第一式取等当且仅当线性相关。第二式取等要求两个非零向量同向，或至少一个为零。''',
        '核心困难':'绝对值抹去了方向。估计和向量的长度时，交叉项保留正负号，反向向量会彼此抵消。',
        '数学思想与可迁移方法':r'''**把交叉项变成距离。** 遇到难以控制的内积，先减掉一个可调的线性项。若 $y\ne0$，取
$$t_*=\frac{\langle x,y\rangle}{\|y\|^2}.$$
残差 $x-t_*y$ 与 $y$ 正交。残差平方非负给出上界，残差为零给出取等条件。可迁移到最小二乘拟合；一般范数未必来自内积，不能直接照搬正交分解。''',
        '数学联系':'正交投影 → 最佳逼近 → 最小二乘。这里只用到直线投影，一般闭子空间的情形尚未证明。',
        '记忆要点':r'试取 $x\ne0,\ y=-x$。内积绝对值达到上界，但和向量长度为零。**共线不等于同向。**'})
    return [plan,first,second,review]

def readings():
    return [dict(type='reading',kind='B',doc='supplement',quick={
        '重大问题':'内积估计已经取等，三角不等式是否也取等？',
        '结论与条件':'实内积空间中，两非零向量须同向。若有零向量，三角不等式自动取等。',
        '先前困难':'只检查线性相关会遗漏反向情形。',
        '数学思想与可迁移方法':r'**把估计链拆开逐步验等。** 从 $\langle x,y\rangle$ 到绝对值要求内积非负；再到范数乘积要求线性相关。多步放缩时也要检查各步等号能否同时成立。',
        '新增价值':r'快速反例：$y=-x\ne0$ 满足共线，却使三角不等式严格。'},locator='模拟讲义 · 补充题',sections={
        '重大问题':'模拟任务：明确取等的必要条件。','先前困难':'绝对值丢失了方向。','准确结论':'非零向量需同向。',
        '证明框架':'分别检查估计链中两次取等。','关键突破':'保留内积符号。','新增价值':'区分两种取等条件。',
        '讨论与推导':'试取一对相反向量即可区分。','知识缺口':'未处理一般范数。'}),
        dict(type='reading',kind='B-S',doc='exchange',locator='模拟讨论 · 投影方法',sections={
        '交流背景':'仅演示交流模板，无真实合作对象。','核心问题':'最优逼近如何依赖空间结构？',
        '主要定理':'直线上的正交投影给出最近点。','方法':'一元最小化。','研究联系':'可与凸优化的投影步骤对照。',
        '合作设想':'没有已确认的合作方向。','知识缺口':'非严格凸空间中最近点的唯一性。'},
        questions=['仅有凸性时，哪一步无法保证最近点唯一？','投影残差的正交性能否由变分不等式替代？','哪些扰动保持投影算子的非扩张性？'])]

def build():
    folder='tests/demo'
    db=lib.connect(folder)
    with db:
        lib.init(db)
        db.execute("update settings set value='1' where key='simulation'")
        for pid,name,statement in [('inner','内积估计','如何控制内积的绝对值？'),('triangle','范数的三角不等式','如何估计和向量的长度？'),('projection','正交投影','最近点何时存在且唯一？')]:
            lib.register(db,dict(type='problem',id=pid,name=name,statement=statement,scope='模拟知识单元 · 仅用于软件验收',msc=['46C05']))
        for uid,title,grade,main,slug in [
            ('anchor','正交分解与两个基本不等式','A','inner','Cauchy–Schwarz_inequality'),
            ('supplement','等号条件中的方向限制','B','triangle','Triangle_inequality'),
            ('exchange','最近点与投影方法','B','projection','Projection_(linear_algebra)'),
            ('brief','零向量情形','C','inner','Zero_vector')]:
            lib.register(db,dict(id=uid,title=title,authors='模拟资料 · 链接仅供概念定位',year=2026,grade=grade,main=main,
                url='https://en.wikipedia.org/wiki/'+slug,reason='验收模板，非真实评级。',bs=uid=='exchange',user_authorized=uid=='exchange',
                summary='任一向量为零时内积估计取等。' if grade=='C' else '自编练习 · 仅演示归档与覆盖记录。',
                related={'triangle':{'role':'other'},'projection':{'role':'tool'}} if grade=='A' else {}))
        notes={}
        for x in example('anchor','inner','triangle','projection',['supplement','brief'])+readings():
            if x['type']=='review':
                for item in x['assessments']:
                    item['monitor']=item['coverage']=='充分覆盖'
            teaching.apply(db,notes,x)
        lib.export(db,folder,notes)
    db.close()

if __name__=='__main__':
    build()
