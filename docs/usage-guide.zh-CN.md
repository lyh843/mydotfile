# 桌面功能与使用指南

这是一套面向 Arch Linux 的 Hyprland 桌面配置。本指南根据仓库当前配置编写，介绍已经接入的功能及使用方法，不是所有配套软件的完整说明书。

> 本仓库尚未在目标设备上完成图形界面和硬件实测。毛玻璃效果、屏幕缩放、全屏交互、背光权限以及睡眠前锁屏，需要在实际使用的电脑上验证。

## 目录

- [首次使用](#首次使用)
- [功能速查](#功能速查)
- [窗口和工作区](#窗口和工作区)
- [底部应用栏](#底部应用栏)
- [顶部状态栏](#顶部状态栏)
- [音量亮度与媒体控制](#音量亮度与媒体控制)
- [电源菜单](#电源菜单)
- [通知历史与勿扰模式](#通知历史与勿扰模式)
- [临时保持亮屏](#临时保持亮屏)
- [锁屏与自动息屏](#锁屏与自动息屏)
- [截图与剪贴板](#截图与剪贴板)
- [中文界面与输入法](#中文界面与输入法)
- [修改外观和默认应用](#修改外观和默认应用)
- [更新配置与排查问题](#更新配置与排查问题)

## 首次使用

### 1. 确认系统与配置版本

安装脚本使用 Arch Linux 的 `pacman`，不要直接在其他发行版上执行。

本文的复制步骤假设使用默认配置目录 `~/.config`。如果你设置了其他 `XDG_CONFIG_HOME`，需要自行同步调整安装位置和引用路径。

仓库使用 `hyprland.conf`，其中 Dock 和 SwayOSD 的图层规则采用 Hyprland 0.53/0.54 格式。已有 Hyprland 会话中可以查看版本：

```sh
hyprctl version
```

旧格式替换方法见本文的[图层规则不兼容](#图层规则不兼容)。如果目标版本只支持 Lua 配置，需要另行迁移，不能直接套用这份配置。

### 2. 安装依赖

在仓库根目录执行：

```sh
sh scripts/install-arch-hyprland-packages.sh
```

软件包清单以[安装脚本](../scripts/install-arch-hyprland-packages.sh)为准。其中包括桌面组件、Dock、SwayOSD、通知服务、输入法、字体和常用应用。

通知辅助脚本只依赖 Python 标准库，无需安装 pip 包。安装脚本不会自动复制配置、设置默认登录 Shell 或启用所有系统服务。

### 3. 准备中文环境和壁纸

编辑 `/etc/locale.gen`，取消 `zh_CN.UTF-8 UTF-8` 这一行的注释，再生成语言环境：

```sh
sudoedit /etc/locale.gen
sudo locale-gen
```

把壁纸放到下面这个位置，桌面和锁屏共用它：

```text
~/Pictures/wallpapers/current.jpg
```

仓库不附带壁纸图片，需要你自己准备。

### 4. 按需启用网络和蓝牙服务

全新安装、且准备使用 NetworkManager 管理网络时：

```sh
sudo systemctl enable --now NetworkManager.service
```

如果当前已有其他网络服务管理连接，先确认迁移方案，不要直接同时启用第二套管理服务。

有蓝牙硬件、需要使用蓝牙时：

```sh
sudo systemctl enable --now bluetooth.service
```

### 5. 复制配置并登录

先检查仓库中的显示器、快捷键和应用设置，避免覆盖你在目标电脑上需要保留的定制。在仓库根目录执行：

```sh
mkdir -p "$HOME/.config"
cp -rv --backup=numbered .config/. "$HOME/.config/"
```

被替换的文件会在原位置保留编号备份，例如 `hyprland.conf.~1~`。需要恢复时，把相应备份复制回原文件名。辅助脚本也在 `.config` 内，不需要额外复制到系统目录或修改执行权限。

随后注销，在登录界面选择 Hyprland 并重新登录。TTY 自动登录桌面的配置方式见根目录 [README](../README.md#login)。

## 功能速查

`Super` 指配置中的主修饰键，通常是键盘上的 Windows 键；Mac 键盘上通常对应 Command 键。`H / J / K / L` 分别表示左、下、上、右。

| 功能 | 使用入口 |
| --- | --- |
| 终端 WezTerm | `Super + Enter` |
| 应用启动器 Rofi | `Super + Space` |
| 文件管理器 Thunar | `Super + E` |
| 浏览器 Firefox | `Super + B` |
| 底部应用栏 | 鼠标移到屏幕底边靠中间的位置 |
| 电源菜单 | 顶部电源图标，或 `Super + Shift + E` |
| 通知历史 | 铃铛左键，或 `Super + N` |
| 勿扰模式 | 铃铛右键，或 `Super + Shift + N` |
| 临时保持亮屏 | 顶部咖啡图标 |
| 立即锁屏 | `Ctrl + Alt + L` |
| 区域截图 | `Super + Print` |
| 整体截图 | `Print` |
| 剪贴板历史 | `Super + C` |
| 重载 Hyprland 配置 | `Super + Shift + R` |

## 窗口和工作区

当前使用 `dwindle` 自动平铺布局，新窗口通常由桌面自动安排位置。

| 操作 | 快捷键或鼠标操作 |
| --- | --- |
| 关闭当前窗口 | `Super + Q` |
| 切换全屏 | `Super + F` |
| 在平铺和悬浮之间切换 | `Super + V` |
| 切换伪平铺状态 | `Super + P` |
| 切换分割方向 | `Super + T` |
| 向左／下／上／右切换焦点 | `Super + H / J / K / L` |
| 向左／下／上／右移动窗口 | `Super + Shift + H / J / K / L` |
| 减少宽度／增加高度／减少高度／增加宽度 | `Super + Ctrl + H / J / K / L`，配置步长为 40 |
| 切换到工作区 1～9 | `Super + 1～9` |
| 把当前窗口移动到工作区 1～9 | `Super + Shift + 1～9` |
| 切换相邻工作区 | 按住 `Super` 滚动鼠标滚轮 |
| 拖动窗口 | `Super + 鼠标左键拖动` |
| 调整窗口大小 | `Super + 鼠标右键拖动` |

注意：`Super + Shift + L` 是向右移动窗口，不是锁屏。锁屏使用 `Ctrl + Alt + L`。

触摸板当前启用了自然滚动、轻触点击，并在打字时禁用触摸板。窗口布局、显示器与输入设备设置都在 [hyprland.conf](../.config/hypr/hyprland.conf) 中。

文件末尾的自动分配应用工作区、画中画等 `windowrule` 示例目前处于注释状态，不是已经启用的功能。

## 底部应用栏

底部使用 `nwg-dock-hyprland`，配置为居中、48px 图标、半透明底板，并由 Hyprland 提供背景模糊。

### 日常操作

1. 将鼠标移到屏幕底边靠中间的位置，唤出应用栏。
2. 点击图标启动应用，或切换到已经运行的应用。
3. 点击应用菜单按钮打开 Rofi，搜索并启动其他应用。
4. 鼠标离开后，应用栏通常约一秒后隐藏。

初次使用时，可以先打开 WezTerm、Firefox 和 Thunar，再右键对应图标，选择 `Pin`（固定）。Dock 自身的菜单文字取决于软件版本和翻译支持，不一定跟随本仓库的中文文案。

### 不占位意味着什么

启动命令没有使用 `-x` 占位参数。Dock 出现时临时覆盖窗口底部，而不是要求平铺窗口缩小或重新排布。

Dock 和唤出热区都使用 `top` 图层，目的是减少对全屏应用的干扰。全屏视频、游戏和多屏环境中的实际行为仍需测试。

### 调整与迁移

| 想调整的内容 | 修改位置 |
| --- | --- |
| 透明度、圆角、边框、间距和悬停反馈 | [Dock 样式](../.config/nwg-dock-hyprland/style.css) |
| 图标大小 | `hyprland.conf` 中 Dock 命令的 `-i 48` |
| 底边误触发较多 | 尝试把 `-hd 0` 改为 `-hd 20`；这是鼠标移动速度过滤，不是悬停延迟 |
| 只在某一显示器使用 | 用 `hyprctl monitors` 查看输出名称，再给启动命令添加 `-o 输出名称` |

修改参数或 CSS 后需要重启 Dock；只重载 Hyprland 不会重跑自启动命令。

固定应用列表不保存在本仓库中，而由 Dock 管理：

```text
${XDG_CACHE_HOME:-$HOME/.cache}/nwg-dock-pinned
```

迁移电脑时要单独备份这个文件，仅复制 `.config` 不会带走固定列表。

## 顶部状态栏

Waybar 左侧显示工作区，中间显示当前窗口标题，右侧放置系统状态和操作入口。

| 项目 | 用法或显示内容 |
| --- | --- |
| 系统托盘 | 显示支持托盘的应用，例如输入法和网络小程序 |
| 铃铛 | 左键打开通知历史；右键切换勿扰；悬停查看数量和状态 |
| 咖啡图标 | 切换最长 30 分钟的保持亮屏状态 |
| 蓝牙 | 点击打开蓝牙管理器；悬停查看连接设备信息 |
| 音量 | 点击打开 `pavucontrol`，管理音量和音频设备 |
| 网络 | 点击打开 `nm-connection-editor`；悬停查看网卡和地址 |
| 电池 | 显示电量和充电状态 |
| 时钟 | 点击在时间与日期时间之间切换；悬停查看中文日期和星期 |
| 电源图标 | 打开电源菜单 |

电池警告阈值是 30%，严重低电量阈值是 15%，目前通过状态栏样式区分。仓库没有另外配置低电量弹窗或自动关机策略。

模块与点击动作在 [Waybar 配置](../.config/waybar/config.jsonc) 中，颜色和尺寸在 [Waybar 样式](../.config/waybar/style.css) 中。

## 音量亮度与媒体控制

SwayOSD 提供音量和亮度浮层，显示图标、进度条和百分比。当前音量上限配置为 100%，浮层位置在屏幕中部偏下。

| 硬件按键 | 功能 |
| --- | --- |
| 音量加／减 | 调整输出音量并显示浮层 |
| 扬声器静音 | 切换输出静音 |
| 麦克风静音 | 切换输入静音，键盘需有对应按键 |
| 亮度加／减 | 调整背光并显示浮层 |
| 播放／暂停 | 通过 `playerctl` 控制媒体播放 |
| 上一首／下一首 | 通过 `playerctl` 切换媒体项目 |

音量和亮度键支持长按重复，静音键不重复。这些音量、静音和亮度绑定允许在锁屏状态下调用；浮层能否在锁屏上显示仍取决于实际环境。

不要给同一个按键再额外绑定一遍 `wpctl` 或 `brightnessctl`，否则一次按键可能调整两次。媒体播放键本身没有接入 SwayOSD 浮层。

亮度调节需要设备支持背光控制，并且当前用户有相应权限。外接显示器不保证能用同一套亮度键控制。

位置、音量上限和百分比开关在 [SwayOSD 配置](../.config/swayosd/config.toml) 中，外观在 [SwayOSD 样式](../.config/swayosd/style.css) 中。显式快捷键方案不需要额外启用 SwayOSD 的 libinput 按键监听服务。

## 电源菜单

点击顶部电源图标，或按 `Super + Shift + E`。

| 选项 | 行为 | 是否二次确认 |
| --- | --- | --- |
| 取消 | 关闭菜单 | 不执行操作 |
| 锁屏 | 启动 Hyprlock | 否 |
| 睡眠 | 请求系统挂起 | 否 |
| 注销 | 退出当前 Hyprland 会话 | 是 |
| 重启 | 请求重启电脑 | 是 |
| 关机 | 请求关闭电脑 | 是 |

主菜单和确认菜单都默认选中“取消”。按 `Esc` 取消；只有在第二层菜单选择“确认”才会执行注销、重启或关机。

原来直接退出桌面的 `Super + Shift + E` 已替换成这个菜单。睡眠不是休眠到磁盘；仓库没有配置独立的休眠菜单项。

首次测试前先保存工作。睡眠前锁屏依赖正在运行的 Hypridle，须在目标电脑上验证挂起与恢复流程。

实现位置：[电源菜单脚本](../.config/rofi/scripts/power-menu.sh)。

## 通知历史与勿扰模式

### 查看历史

1. 左键点击铃铛，或按 `Super + N`。
2. 在“通知历史”中搜索并选择一条记录。
3. 查看通知详情，关闭弹窗后继续使用桌面。

没有记录时显示“暂无历史通知”。查看详情不会重新发送旧通知，也不会关闭勿扰模式。

### 切换勿扰

右键点击铃铛，或按 `Super + Shift + N`。开启后铃铛变为暂停样式，并使用琥珀色提示；悬停可查看勿扰状态、历史数量和待显示数量。

铃铛旁边的数字是历史通知数量，不是未读数。状态通常在五秒内更新。

Dunst 当前最多保留 20 条历史记录。这不是持久化通知档案，也不会把应用发来的英文通知自动翻译成中文。

通知显示样式和历史长度在 [Dunst 配置](../.config/dunst/dunstrc) 中，状态与历史菜单逻辑在 [通知辅助脚本](../.config/waybar/scripts/notifications.py) 中。

## 临时保持亮屏

看资料或演示时，点击顶部咖啡图标。

- 未开启时，自动锁屏和息屏按原配置运行。
- 开启后显示琥珀色 `30分`，暂停自动空闲锁屏和息屏。
- 再次点击可提前关闭。
- 最长 30 分钟后，Waybar 自动释放这次空闲抑制。
- 重启 Waybar 后，控制项默认关闭。

`30分` 表示时间上限，不是实时倒计时。

> 开启期间自动锁屏会暂停。离开电脑时仍应主动按 `Ctrl + Alt + L` 锁屏。

该功能不会停止 Hypridle，手动锁屏和睡眠前锁屏流程保持不变。其他应用也可能持有自己的空闲抑制，因此关闭咖啡按钮并不保证立即锁屏。

要修改时间上限，调整 [Waybar 配置](../.config/waybar/config.jsonc) 中 `idle_inhibitor.timeout`，单位是分钟。

## 锁屏与自动息屏

当前自动空闲处理配置为：

| 条件 | 动作 |
| --- | --- |
| 空闲 300 秒 | 请求锁屏 |
| 空闲 600 秒 | 关闭显示输出 |
| 恢复活动 | 恢复显示输出 |
| 系统进入睡眠前 | 请求锁屏 |
| 睡眠恢复后 | 恢复显示输出 |

手动锁屏使用 `Ctrl + Alt + L`，也可以从电源菜单选择“锁屏”。

锁屏界面显示时钟、中文日期和密码输入框，验证状态使用中文提示。手动锁屏不必等待空闲计时。

定时和睡眠钩子在 [Hypridle 配置](../.config/hypr/hypridle.conf) 中；密码框、字体和背景在 [Hyprlock 配置](../.config/hypr/hyprlock.conf) 中。

## 截图与剪贴板

### 截图

| 快捷键 | 当前行为 |
| --- | --- |
| `Super + Print` | 框选区域，交给 Swappy 编辑 |
| `Print` | 截取显示布局，交给 Swappy 编辑；多屏时可能包含多个输出 |

在 Swappy 中完成需要的标注，再选择保存或复制。仓库没有配置自动保存目录、自动命名规则或当前活动窗口的独立截图快捷键。

### 剪贴板历史

桌面启动时会监听文本和图片剪贴板，并交给 `cliphist` 保存历史。

按 `Super + C` 打开“剪贴板”，搜索并选择历史项目。选中的内容会重新进入剪贴板，再到目标应用中执行粘贴。

剪贴板历史可能包含密码、令牌等敏感内容，应留意你复制的内容。仓库当前没有配置专门的“清空历史”按钮。

截图和剪贴板入口都在 [hyprland.conf](../.config/hypr/hyprland.conf) 中。

## 中文界面与输入法

仓库内可配置的菜单、提示、状态文字、锁屏验证和日期已使用简体中文。应用名称、设备名称和通知原文保持原样；第三方程序自身的菜单取决于其中文支持。

语言配置同时存在于 [会话环境配置](../.config/environment.d/20-locale.conf) 和 [hyprland.conf](../.config/hypr/hyprland.conf) 中，修改时需要保持一致：

| 配置项 | 当前值或作用 |
| --- | --- |
| `LANG`、`LC_CTYPE`、`LC_MESSAGES` | `zh_CN.UTF-8` |
| `LANGUAGE` | `zh_CN:zh`，供支持它的应用选择翻译 |
| `LC_TIME` | `zh_CN.UTF-8`，用于中文日期 |
| Waybar 时钟 `locale` | `zh_CN.UTF-8` |

Fcitx5 会随桌面启动，安装脚本包含 Rime 输入法和配置工具。打开应用启动器搜索输入法配置工具，或执行：

```sh
fcitx5-configtool
```

在配置工具中确认 Rime 已启用，检查输入法方案和切换快捷键。仓库没有预设一套 Rime 方案，也没有固定输入法切换快捷键，以目标机器上的配置为准。

## 修改外观和默认应用

路径中的 `.config` 指仓库内文件；复制后，相应生效文件位于 `~/.config`。

| 想修改的内容 | 对应文件 |
| --- | --- |
| 默认终端、浏览器和文件管理器 | [hyprland.conf](../.config/hypr/hyprland.conf) 顶部的 `$terminal`、`$browser`、`$fileManager` |
| 显示器、平铺间距、窗口圆角、动画、快捷键和触摸板 | [hyprland.conf](../.config/hypr/hyprland.conf) |
| 状态栏模块、提示和点击行为 | [Waybar 配置](../.config/waybar/config.jsonc) |
| 状态栏颜色、字号和模块宽度 | [Waybar 样式](../.config/waybar/style.css) |
| Dock 玻璃外观 | [Dock 样式](../.config/nwg-dock-hyprland/style.css) |
| 音量亮度浮层 | [SwayOSD 配置](../.config/swayosd/config.toml)、[样式](../.config/swayosd/style.css) |
| 启动器外观与提示 | [Rofi 配置](../.config/rofi/config.rasi) |
| 通知位置、样式与历史长度 | [Dunst 配置](../.config/dunst/dunstrc) |
| 自动锁屏和息屏时间 | [Hypridle 配置](../.config/hypr/hypridle.conf) |
| 桌面壁纸 | [Hyprpaper 配置](../.config/hypr/hyprpaper.conf) |
| 锁屏背景和输入框 | [Hyprlock 配置](../.config/hypr/hyprlock.conf) |
| 终端字号和标签栏 | [WezTerm 配置](../.config/wezterm/wezterm.lua) |

更换壁纸文件路径时，同时修改 Hyprpaper 和 Hyprlock。只替换 `current.jpg` 文件时不需要更改这两个路径。

更换默认终端时，还要检查 Rofi 配置中的 `terminal`。固定在 Dock 中的应用由 Dock 自行管理，不会随这些变量自动替换。

当前 WezTerm 字号为 11.5，单标签时隐藏标签栏，`enable_wayland` 保持为 `false`。代理环境配置目前没有启用代理变量；本仓库不提供代理开关。

## 更新配置与排查问题

### 改完以后怎样生效

| 修改内容 | 建议操作 |
| --- | --- |
| Hyprland 快捷键、窗口设置或图层规则 | 复制到生效位置后按 `Super + Shift + R` |
| Waybar 模块、参数或外观 | 重启 Waybar；不熟悉进程管理时可注销后重新登录 |
| Dock 参数或 CSS | 重启 Dock |
| SwayOSD 配置或 CSS | 重启 `swayosd-server` |
| Dunst 或 Hypridle 配置 | 重启对应进程，或重新登录 |
| 会话语言和输入法环境变量 | 注销并重新登录 |
| 新增自启动程序 | 重新登录，或在会话中手动启动一次 |

`hyprctl reload` 不会重新执行 `exec-once`。在仓库里修改文件也不会自动同步到已经复制过的 `~/.config`。

### 图层规则不兼容

当前 Dock 和 SwayOSD 使用三条较新的图层规则。若目标 Hyprland 使用旧规则语法，把这三条替换为下面五条：

```ini
layerrule = blur, ^nwg-dock$
layerrule = ignorealpha 0.01, ^nwg-dock$
layerrule = noanim, ^hotspot$
layerrule = blur, ^swayosd$
layerrule = ignorealpha 0.01, ^swayosd$
```

不要同时启用新旧两套写法。此替换不适用于迁移到 Lua 配置。

### 常见现象

| 现象 | 优先检查 |
| --- | --- |
| 重载后新功能没出现 | 新依赖是否安装；配置是否复制；是否需要重启对应程序 |
| Dock 不出现 | 底边靠中间的热区、Dock 进程、输出屏幕设置 |
| Dock 或 OSD 只有透明，没有模糊 | `hyprctl configerrors` 和 `hyprctl layers`；图层规则是否与版本匹配 |
| 音量或亮度没有浮层 | `swayosd-server` 是否启动；运行客户端命令查看错误 |
| 外接屏亮度不变化 | 硬件控制方式和权限，不能默认视为普通背光设备 |
| 铃铛显示警告 | Dunst 是否运行；通知脚本是否复制；Python 是否可用 |
| 长时间不自动锁屏 | 咖啡图标是否开启；其他应用是否持有抑制；Hypridle 是否运行 |
| 界面仍有英文 | 是否生成中文 locale 并重新登录；是否属于应用名、通知原文或第三方内置文案 |
| 中文或图标显示方框 | 字体依赖是否安装；实际使用的字体是否包含相应字符 |

以下命令适合在目标 Hyprland 会话中收集反馈：

```sh
hyprctl version
hyprctl configerrors
hyprctl monitors
hyprctl layers
```

通知面板单独排查：

```sh
python3 "$HOME/.config/waybar/scripts/notifications.py" status
```

亮度单独排查；这条命令会尝试提高亮度：

```sh
swayosd-client --brightness raise
```

请反馈截图、复现操作、软件版本和终端报错。不要为了运行桌面组件而改用 root 启动它们。

### 本地检查与实机验证

在仓库根目录运行：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

测试使用替身电源命令，不会真的锁屏、挂起、重启或关机。这些测试不能代替图形界面和硬件测试。

建议在目标机器上逐项确认：

- [ ] Dock 显隐时，平铺窗口没有被挤动。
- [ ] Dock 和 OSD 的毛玻璃效果正常，全屏应用没有受到不必要的遮挡。
- [ ] 音量、静音、麦克风静音和亮度按键符合硬件实际情况。
- [ ] 电源主菜单和确认菜单都能安全取消。
- [ ] 勿扰模式开启时，仍能浏览历史而不解除勿扰。
- [ ] 保持亮屏能提前关闭，也能到时自动恢复。
- [ ] 保持亮屏开启时，手动锁屏仍可用。
- [ ] 睡眠前锁屏、睡眠恢复和多显示器缩放正常。

快速测试保持亮屏超时时，可以临时把 `idle_inhibitor.timeout` 改成 `0.1`，重启 Waybar，验证约六秒后恢复，再改回 `30`。
