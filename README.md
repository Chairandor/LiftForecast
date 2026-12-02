# 梯先知宿舍楼仿真

AnyLogic 宿舍楼出行仿真。模型包含三台电梯、两条楼梯，以及显示实时状态的 1 楼和 2 楼客梯厅大屏。

## 在本地运行

1. 克隆整个仓库，保持模型和四份 CSV 输入表在同一目录。
2. 用 AnyLogic 桌面端打开 `DormCampusSchedule.alp`。此项目使用 AnyLogic PLE 8.9.10 验证。
3. 在工程树选中 `DormCampusLiftGuide → Simulation`，按 F7 构建、F5 运行。点击 1F 或 2F 查看对应大屏。

`scenario.csv` 可选择工作日或周末。每次仿真生成的 `planned_*.csv` 保存在模型目录，由 Git 忽略。

## 小屏开发

从 `main` 建立 `feature/floor-displays` 分支，小屏接入后向 `main` 提交 Pull Request。先在 1 楼 A 梯验证一块小屏，再扩展到其他楼层。

小屏通过 `Main.getLiftScreenFrame()` 读共用数据。梯号 A、B、C 分别对应 0、1、2，楼层使用 1–12。货梯仅在工作日 08:00 至 14:00 接客，2 楼全天不停靠。接口和前方候梯人数口径见 [场景说明](场景说明.md)。
