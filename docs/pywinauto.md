# GUI自动化

进行某窗口内控件的自动化大致需以下几步：

- 基于`psutil`，根据EXE名获得并连接到窗口进程

```python
from pywinauto import Application
import psutil

# 1. 先用 psutil 找到进程
for proc in psutil.process_iter(['pid', 'name']):
    if proc.info['name'].lower() == 'adjust_pmic_20231123_1754.exe':
        pid = proc.info['pid']
        break
else:
    raise RuntimeError("未找到 Adjust_PMIC_20231123_1754.exe 进程")

# 2. 连接到该进程
app = Application(backend="uia").connect(process=pid)

# 3. 拿到主窗口
dlg = app.top_window()
print(dlg.window_text())
```

- 通过`UISpy.exe`，获取要操作控件的Auto id和控件类型，

![image-20251109164934014](pywinauto.assets/image-20251109164934014.png)

- 根据auto_id绑定控件，并操作

```python
index = dlg.child_window(auto_id="jcColorAnalyzerClass.centralWidget.groupBox.tabWidget.qt_tabwidget_stackedwidget.dialog.gb_messetting.pbMeasure", control_type="Button")

# 按钮控件点击操作
index.click()
```



# 控件类型

| control_type |              |
| ------------ | ------------ |
| Button       |              |
| RadioButton  |              |
| Edit         | 文本百年机框 |

