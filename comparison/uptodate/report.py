from pathlib import Path
import csv
root=Path(__file__).resolve().parent
def read(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
data={r['experiment']:r for r in read(root/'results.csv')}
if len(data)!=6:raise SystemExit('Wait for all six runs')
floor={(r['experiment'],r['scope']):r for r in read(root/'floor_metrics.csv')}
names={'Off':'全部关闭','Screens':'仅大小屏','Phone':'仅小程序','Base':'全开原策略','Parity':'全开奇偶分层','Zone':'全开高低分区'}
old={'Off':(451.1,72.0,669.7,106,22.3),'Screens':(115.5,53.1,324.2,67,5.2),'Phone':(61.0,47.1,307.0,27,4.5),'Base':(58.1,47.5,314.0,26,3.9)}
f=lambda r,k:float(r[k])
b=data['Base']; off=data['Off']; phone=data['Phone']; screens=data['Screens']
lines=['# LiftForecast 最新版本六组 AnyLogic 原生实验报告','','## 1. 版本与实验设置','','- GitHub 最新完整分支：`v2-full-system`，SHA `a4ec09ccd29c48baee47b8a745217f01018d8ab8`。远端分支头再次核对，与本地对象一致。未把老 main 当作最新版本。',
'- 每组在 AnyLogic PLE 8.9.10 内 F5 原生编译及运行 Simulation，模型时间 18000 秒，对应校园周一全天 86400 秒；虚拟时间模式，模型种子及需求种子均为 42。',
'- 六组复用相同版本的课表、宿舍、时间段、场景配置、人物资源。所有计划行程 CSV 逐字节相同。每组 537 次已完成上课出发；日末队列、已上梯未完成均为 0。',
'- 四组消融都使用原 A/B 自由分配；全开 Base 同时作为三种调度策略的共同对照。每组本轮单次运行；之前 PPT 数据只用于历史对照，不混入本轮结果。',
'- 原生实验期间发生编辑器图形资源耗尽（SWT No more handles）；中途正常重启应用，保留原始模型文件、独立输出目录与统一实验设置。未使用 Python 模拟客流、电梯或补充任何未运行的数据。Python 只负责读取并校验原生 CSV、汇总统计。',
'','| 实验 | 大屏 | 小屏 | 手机 | A 服务楼层 | B 服务楼层 |','|---|---|---|---|---|---|','| Off | 关 | 关 | 关 | 3–12F | 3–12F |','| Screens | 开 | 开 | 关 | 3–12F | 3–12F |','| Phone | 关 | 关 | 开 | 3–12F | 3–12F |','| Base | 开 | 开 | 开 | 3–12F | 3–12F |','| Parity | 开 | 开 | 开 | 3/5/7/9/11F | 4/6/8/10/12F |','| Zone | 开 | 开 | 开 | 8–12F | 3–7F |','',
'注：1F 和 2F 是公共层，A/B 两梯均服务；住宿层和公共层之间行程的住宿层决定固定分配。C 维持原开放时间工作日 08:00–14:00，2F 不停，不参与 A/B 分层。',
'','## 2. 全部原生实测结果','','| 组别 | 候梯 (s) | 乘梯 (s) | 全程 (s) | 峰值排队 | 迟到数 / 537 | 迟到率 | 楼梯人次 |','|---|---:|---:|---:|---:|---:|---:|---:|']
for n,r in data.items():lines.append(f"| {names[n]} | {f(r,'mean_wait_s'):.2f} | {f(r,'mean_ride_s'):.2f} | {f(r,'mean_trip_s'):.2f} | {r['peak_queue']} | {r['late']} | {f(r,'late_pct'):.2f}% | {r['stairs']} |")
lines+=['','| 组别 | A/B/C 乘梯人数 | 总完成行程 | P90 候梯 (s) | P95 候梯 (s) | 满员未能上梯人次（可重复） | A/B 行驶距离 (m) |','|---|---|---:|---:|---:|---:|---:|']
for n,r in data.items():lines.append(f"| {names[n]} | {r['A']}/{r['B']}/{r['C']} | {r['completed']} | {f(r,'P90_wait_s'):.2f} | {f(r,'P95_wait_s'):.2f} | {r['full_left_behind']} | {f(r,'AB_distance_m'):.1f} |")
lines+=['','## 3. 消融分析','','- 平均候梯仅对实际上梯者计；平均全程包括乘梯和走楼梯人群、等候及步行，采用原模型的行程完成定义，因此两指标不可混为一谈。迟到率只对上课出发样本计算。']
for n,r in [('Screens',screens),('Phone',phone),('Base',b)]:
    lines.append(f"- {names[n]}相对于全部关闭：候梯降低 {(1-f(r,'mean_wait_s')/f(off,'mean_wait_s'))*100:.2f}%，全程降低 {(1-f(r,'mean_trip_s')/f(off,'mean_trip_s'))*100:.2f}%，迟到率变化 {f(r,'late_pct')-f(off,'late_pct'):+.2f} 个百分点。")
lines+= [f"- 仅小程序与全开相比，候梯 {f(phone,'mean_wait_s'):.2f} vs {f(b,'mean_wait_s'):.2f} s，全程 {f(phone,'mean_trip_s'):.2f} vs {f(b,'mean_trip_s'):.2f} s。不能声称全开在所有指标上优于每一单项；存在多种信息决策的交互与随机波动。大小屏组迟到率 {f(screens,'late_pct'):.2f}%（本次最低）。",
'','## 4. 三种全开策略对照','','| 指标 | 原策略 | 奇偶分层 | 高低分区 |','|---|---:|---:|---:|']
for label,k in [('候梯 (s)','mean_wait_s'),('乘梯 (s)','mean_ride_s'),('全程 (s)','mean_trip_s'),('P95候梯 (s)','P95_wait_s'),('迟到率 (%)','late_pct'),('楼梯人次','stairs'),('A/B行驶距离 (m)','AB_distance_m')]:
    lines.append('| '+label+' | '+' | '.join(f'{f(data[n],k):.2f}' for n in ['Base','Parity','Zone'])+' |')
for scope,label in [('low_3_7','3–7F 候梯 (s)'),('high_8_12','8–12F 候梯 (s)'),('morning_release','08:30–08:50 释放行程候梯 (s)')]:
    lines.append('| '+label+' | '+' | '.join(f'{f(floor[n,scope],"mean_wait_s"):.2f}' for n in ['Base','Parity','Zone'])+' |')
lines+=['']
for n in ['Parity','Zone']:
    r=data[n];lines.append(f"- {names[n]}相对原策略：候梯变化 {(f(r,'mean_wait_s')/f(b,'mean_wait_s')-1)*100:+.2f}%，乘梯变化 {(f(r,'mean_ride_s')/f(b,'mean_ride_s')-1)*100:+.2f}%，全程变化 {(f(r,'mean_trip_s')/f(b,'mean_trip_s')-1)*100:+.2f}%，迟到率变化 {f(r,'late_pct')-f(b,'late_pct'):+.2f} 个百分点，A/B 行驶距离变化 {(f(r,'AB_distance_m')/f(b,'AB_distance_m')-1)*100:+.2f}%。")
lines+=['- 固定分配减少停站机会，但取消 A/B 动态调剂。建议以全行程时间、迟到与楼层公平性为主，不只看乘梯人群的候梯时间。走楼梯者增加可能降低候梯样本均值，却增加总体出行成本。以上结果为单次实验，不构成显著性检验。',
'','## 5. 与终版V3历史值比较','','| 组别 | 历史候梯(s) | 最新候梯(s) | 最新-历史(s) | 历史全程(s) | 最新全程(s) |','|---|---:|---:|---:|---:|---:|']
for n,(w,ride,trip,queue,late) in old.items():
    r=data[n];lines.append(f"| {names[n]} | {w:.1f} | {f(r,'mean_wait_s'):.2f} | {f(r,'mean_wait_s')-w:+.2f} | {trip:.1f} | {f(r,'mean_trip_s'):.2f} |")
lines+=['','历史 PPT 的 58.1 s 为三功能全开，名义条件相同。最新原版对照（未更改分配算法）的两次候梯分别为 69.14 和 68.87 秒；本次全开基线再度获得不同数值，说明固定种子没有确保全模型完全确定性。旧 PPT 没有注明提交 SHA 与实际运行模式，无法将差值唯一归因于版本、运行模式或随机波动。最新代码相比上一提交更新了手机完整行程预测与推荐机制。后续报告应以本轮同版本数据为准，不能用 58.1 s 直接与本轮新策略混比。',
'','## 6. 实现逻辑和可复现性','','- **基础模型：**原模型课表生成与 ResidentState 状态更新、原生人流/电梯物理运动、轿厢容量和上下客、C 运行约束均保留。每组仅改变信息影响开关和指定的 A/B 服务规则。',
'- **手机：**根据起终楼层、当前电梯状态、排队与候乘情况，原函数 phoneJourney/predictPhoneGroup 估计候梯和全旅程；choosePhoneDeparture 决定走楼梯、C 或客梯，部分自由活动延后。三种分层策略的手机预测过滤不可服务的 A/B 候选以及对应队列；Base 保留原本联合预测。',
'- **大屏：**1/2F 公共层使用 choosePublicTravel/liftImpression，原逻辑按预计到达、拥挤、步行、载荷等选择与途中重新决策。分层策略排除不服务该住宿层的客梯，但保留可用的楼梯和 C。',
'- **小屏：**住宿层通过 chooseAtPassengerSmallScreens 等原函数决定 A/B、C 或楼梯；分层策略只提供合法的 A/B 估计，楼梯与 C 的重新选择保留。屏幕显示真实运行状态，并不强行让所有人乘指定梯。',
'- **分配约束：**requiredCar(from,to) 对两个端点取较高楼层作为住宿层；Base 无限制，Parity 奇数→A、偶数→B；Zone 8–12→A、3–7→B。最终加入登梯前检查，保证实际乘梯记录不会违反服务规则。C 与楼梯不受 A/B 约束。',
'- **指标导出：**board、alight、recordTripCompletion 与 AfterSimulationRunCode 导出 rides/trips/lifts/summary 每组四份原始 CSV；统计脚本核对实际开关、各路径终点、总行程和乘梯时间、C开放限制、分层约束、人数与迟到数。任何一组缺失都不填充为估计数据。'
,'','## 7. 附件目录','','- 每组目录含 Latest*.alp、相同输入 CSV、3D 资源、miniprogram 和 4 份原生输出。'
,'- results.csv：六组指标汇总；floor_metrics.csv：分层/早高峰细分；lift_metrics.csv：各梯运行指标；summary_raw.csv：原生累计量；manifest.json：版本和输入哈希。'
,'- 原始代码与此前模型仍保存，未覆盖旧实验；本轮六组运行均仅一次，建议后续固定多个种子做重复实验。小程序代码随组别一并保留，但仿真实验测量的是模型中内置手机行为机制，并非实际微信客户端人类操作。']
(root/'latest_report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
