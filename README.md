# MCCA

基于全新架构的 交错战线 CrossCore 小助手。图像技术 + 模拟控制，解放双手！  
由 [MaaFramework](https://github.com/MaaXYZ/MaaFramework) 强力驱动！

## 功能介绍

目前已有的功能：

1. 启动游戏
2. 每日免费礼包
3. 每日探索（默认按关卡可用上限扫荡，体力药需主动开启）
4. 镜像竞技（按战力和积分选敌，默认打完免费挑战次数）
5. 基建(换班+好友换抽)
6. 周本（碎星虚影先领可领的奖励，再挑战至本周 600 微晶。需提前配好一队）
7. 领取奖励(邮箱+每日+通行证)
8. 关闭游戏

此外还提供军演竞技（角斗场）、主线刷取、芯片制造和筛选等可选任务。

## 使用说明

下载地址：<https://github.com/Airlient/MCCA/releases>
1. MuMu模拟器需要关闭模拟器设置中的“后台挂机时保活运行”
2. 运行过程MaaPiCli窗口出现红字是正常的
3. 模拟器不能有中文路径
4. 模拟器窗口大小要16:9，最好建议是使用720p分辨率
5. 运行卡住请将debug文件夹中的maa.log发出来，并附带出错时的游戏截图

### Windows

- 下载 `MCCA-win-x86_64-v1.7.11.zip`，解压到独立目录，运行 `MFAAvalonia.exe`。
- 新建 MFA 配置时可选「日常」预设，默认勾选日常与周常共 10 项，其余任务可在完整列表中按需添加。
- 需要 x64 .NET 10 Runtime。Python 和任务依赖随包提供。
- 首次运行请选择你的模拟器与日常任务。镜像竞技默认打满免费次数。


### macOS

- 若使用 Intel 处理器，请下载 `MCCA-macos-x86_64-vXXX.zip`
- 若使用 M1, M2 等 arm 处理器，请下载 `MCCA-macos-aarch64-vXXX.zip`
- 使用方式：

  ```bash
  chmod a+x MaaPiCli
  ./MaaPiCli
  ```

### Linux

~~用 Linux 的大佬应该不需要我教~~

## 图形化界面

- Windows 正式包使用 [MFAAvalonia](https://github.com/MaaXYZ/MFAAvalonia) v2.16.4
- 图形化界面需要 x64 .NET 10 Runtime
- 解压后运行 `MFAAvalonia.exe`
- MCCA 的更新从本仓库的 Release 下载。

## 其他说明

- 添加 `-d` 参数可跳过交互直接运行任务，如 `./MaaPiCli.exe -d`
- 反馈问题请附上日志文件 `debug/maa.log`，谢谢！


## How to build

**如果你要编译源码才看这节，否则直接 [下载](https://github.com/Airlient/MCCA/releases) 即可**

0. 完整克隆本项目及子项目

    ```bash
    git clone --recursive https://github.com/Airlient/MCCA.git
    ```

1. 下载 MaaFramework 的 [Release 包](https://github.com/MaaXYZ/MaaFramework/releases)，解压到 `deps` 文件夹中
2. 安装

    ```python
    python ./tools/install.py
    ```

生成的二进制及相关资源文件在 `install` 目录下

### Windows 兼容性构建

当前流程已将 `is_sub` / `interrupt` 迁移为 `[JumpBack]`。兼容包固定使用 MFAAvalonia v2.16.4 与其匹配的 MaaFramework v5.14.3。
在仓库根目录运行以下命令，可使用固定版本的官方组件打包 Windows x64 版本：

```powershell
python tools/build_windows.py --output build/MCCA-win-x86_64-v1.7.11
```

脚本会校验依赖压缩包的 SHA-256，生成程序目录、ZIP 和 `BUILD-MANIFEST.json`。
输出目录必须尚不存在；启动其中的 `MFAAvalonia.exe`，需要 x64 .NET 10 Runtime。
本地构建还包含已实机验证的每日礼包、限时贸易和周本活动横向翻页修复。

## 开发相关

- [MaaFramework 快速开始](https://github.com/MaaXYZ/MaaFramework/blob/main/docs/zh_cn/1.1-%E5%BF%AB%E9%80%9F%E5%BC%80%E5%A7%8B.md)

## Join us

- MCCA 交流群：950540737
- MaaFramework 开发交流 QQ 群: 595990173

## 鸣谢

本项目由 **[MaaFramework](https://github.com/MaaXYZ/MaaFramework)** 强力驱动！

