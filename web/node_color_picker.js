import { app } from "../../scripts/app.js";

// RGB转HSV
function rgbToHsv(r, g, b) {
    r /= 255;
    g /= 255;
    b /= 255;
    
    const max = Math.max(r, g, b);
    const min = Math.min(r, g, b);
    const delta = max - min;
    
    let h = 0;
    let s = max === 0 ? 0 : delta / max;
    let v = max;
    
    if (delta !== 0) {
        if (max === r) {
            h = ((g - b) / delta + (g < b ? 6 : 0)) / 6;
        } else if (max === g) {
            h = ((b - r) / delta + 2) / 6;
        } else {
            h = ((r - g) / delta + 4) / 6;
        }
    }
    
    return { h: h * 360, s: s * 100, v: v * 100 };
}

// HSV转RGB
function hsvToRgb(h, s, v) {
    h = h / 360;
    s = s / 100;
    v = v / 100;
    
    const i = Math.floor(h * 6);
    const f = h * 6 - i;
    const p = v * (1 - s);
    const q = v * (1 - f * s);
    const t = v * (1 - (1 - f) * s);
    
    let r, g, b;
    switch (i % 6) {
        case 0: r = v; g = t; b = p; break;
        case 1: r = q; g = v; b = p; break;
        case 2: r = p; g = v; b = t; break;
        case 3: r = p; g = q; b = v; break;
        case 4: r = t; g = p; b = v; break;
        case 5: r = v; g = p; b = q; break;
    }
    
    return {
        r: Math.round(r * 255),
        g: Math.round(g * 255),
        b: Math.round(b * 255)
    };
}

// RGB转HEX
function rgbToHex(r, g, b) {
    return "#" + [r, g, b].map(x => {
        const hex = x.toString(16);
        return hex.length === 1 ? "0" + hex : hex;
    }).join("");
}

// HEX转RGB
function hexToRgb(hex) {
    const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
    return result ? {
        r: parseInt(result[1], 16),
        g: parseInt(result[2], 16),
        b: parseInt(result[3], 16)
    } : { r: 53, g: 53, b: 53 };
}

// 创建颜色选择器
function createColorPicker(node, currentColor) {
    const rgb = hexToRgb(currentColor);
    const hsv = rgbToHsv(rgb.r, rgb.g, rgb.b);
    
    let currentH = hsv.h;
    let currentS = hsv.s;
    let currentV = hsv.v;
    
    // 创建遮罩层
    const overlay = document.createElement("div");
    overlay.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(0, 0, 0, 0.8);
        z-index: 999999;
        display: flex;
        align-items: center;
        justify-content: center;
    `;
    
    // 创建弹窗
    const modal = document.createElement("div");
    modal.style.cssText = `
        background: linear-gradient(135deg, #2d2d2d 0%, #1a1a1a 100%);
        border: 2px solid rgba(100, 189, 200, 0.4);
        border-radius: 16px;
        padding: 30px;
        box-shadow: 0 20px 60px rgba(0, 0, 0, 0.9);
        max-width: 480px;
        animation: modalFadeIn 0.3s ease;
    `;
    
    // 标题
    const title = document.createElement("h2");
    title.textContent = "🎨 修改节点颜色";
    title.style.cssText = `
        color: white;
        margin: 0 0 20px 0;
        font-size: 22px;
        font-weight: bold;
        text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.5);
        text-align: center;
    `;
    
    // 节点名称
    const nodeName = document.createElement("div");
    nodeName.textContent = node.title || node.type;
    nodeName.style.cssText = `
        color: rgba(100, 189, 200, 1);
        margin-bottom: 20px;
        font-size: 15px;
        text-align: center;
    `;
    
    // 主要容器
    const mainContainer = document.createElement("div");
    mainContainer.style.cssText = `
        display: flex;
        gap: 20px;
        margin-bottom: 20px;
    `;
    
    // 左侧：颜色画板容器
    const canvasContainer = document.createElement("div");
    canvasContainer.style.cssText = `
        flex: 1;
    `;
    
    // 颜色画板
    const colorCanvas = document.createElement("canvas");
    colorCanvas.width = 280;
    colorCanvas.height = 280;
    colorCanvas.style.cssText = `
        width: 100%;
        border-radius: 8px;
        cursor: crosshair;
        border: 2px solid rgba(100, 189, 200, 0.3);
    `;
    const ctx = colorCanvas.getContext("2d");
    
    // 色相滑块
    const hueSliderContainer = document.createElement("div");
    hueSliderContainer.style.cssText = `
        margin-top: 15px;
        position: relative;
        height: 20px;
        border-radius: 10px;
        overflow: hidden;
        cursor: pointer;
        border: 2px solid rgba(100, 189, 200, 0.3);
    `;
    
    const hueCanvas = document.createElement("canvas");
    hueCanvas.width = 280;
    hueCanvas.height = 20;
    hueCanvas.style.cssText = `
        width: 100%;
        height: 100%;
        display: block;
    `;
    const hueCtx = hueCanvas.getContext("2d");
    
    // 绘制色相条
    function drawHueBar() {
        const gradient = hueCtx.createLinearGradient(0, 0, hueCanvas.width, 0);
        for (let i = 0; i <= 360; i += 60) {
            gradient.addColorStop(i / 360, `hsl(${i}, 100%, 50%)`);
        }
        hueCtx.fillStyle = gradient;
        hueCtx.fillRect(0, 0, hueCanvas.width, hueCanvas.height);
    }
    drawHueBar();
    
    // 色相指示器
    const hueIndicator = document.createElement("div");
    hueIndicator.style.cssText = `
        position: absolute;
        top: 50%;
        width: 6px;
        height: 24px;
        background: white;
        border: 2px solid black;
        border-radius: 3px;
        transform: translate(-50%, -50%);
        pointer-events: none;
        box-shadow: 0 2px 4px rgba(0,0,0,0.5);
    `;
    hueSliderContainer.appendChild(hueCanvas);
    hueSliderContainer.appendChild(hueIndicator);
    
    // 右侧：预览和输入
    const rightPanel = document.createElement("div");
    rightPanel.style.cssText = `
        width: 140px;
        display: flex;
        flex-direction: column;
        gap: 12px;
    `;
    
    // 颜色预览
    const preview = document.createElement("div");
    preview.style.cssText = `
        width: 100%;
        height: 80px;
        border-radius: 8px;
        border: 2px solid rgba(100, 189, 200, 0.3);
        background: ${currentColor};
        transition: background 0.1s ease;
    `;
    
    // HEX输入
    const hexContainer = document.createElement("div");
    hexContainer.style.cssText = `
        display: flex;
        flex-direction: column;
        gap: 5px;
    `;
    
    const hexLabel = document.createElement("label");
    hexLabel.textContent = "HEX";
    hexLabel.style.cssText = `
        color: rgba(255, 255, 255, 0.7);
        font-size: 12px;
        font-weight: 500;
    `;
    
    const hexInput = document.createElement("input");
    hexInput.type = "text";
    hexInput.value = currentColor.toUpperCase();
    hexInput.style.cssText = `
        padding: 8px;
        background: rgba(0, 0, 0, 0.4);
        border: 1px solid rgba(100, 189, 200, 0.3);
        border-radius: 6px;
        color: white;
        font-family: monospace;
        font-size: 13px;
        width: 100%;
        box-sizing: border-box;
    `;
    
    hexContainer.appendChild(hexLabel);
    hexContainer.appendChild(hexInput);
    
    // RGB输入
    const rgbContainer = document.createElement("div");
    rgbContainer.style.cssText = `
        display: flex;
        flex-direction: column;
        gap: 8px;
    `;
    
    const createRgbInput = (label, value) => {
        const container = document.createElement("div");
        container.style.cssText = `
            display: flex;
            align-items: center;
            gap: 8px;
        `;
        
        const labelEl = document.createElement("span");
        labelEl.textContent = label;
        labelEl.style.cssText = `
            color: rgba(255, 255, 255, 0.7);
            font-size: 12px;
            width: 15px;
            font-weight: 500;
        `;
        
        const input = document.createElement("input");
        input.type = "number";
        input.min = "0";
        input.max = "255";
        input.value = value;
        input.style.cssText = `
            flex: 1;
            padding: 6px 8px;
            background: rgba(0, 0, 0, 0.4);
            border: 1px solid rgba(100, 189, 200, 0.3);
            border-radius: 6px;
            color: white;
            font-size: 13px;
            width: 100%;
        `;
        
        container.appendChild(labelEl);
        container.appendChild(input);
        return { container, input };
    };
    
    const rInput = createRgbInput("R", rgb.r);
    const gInput = createRgbInput("G", rgb.g);
    const bInput = createRgbInput("B", rgb.b);
    
    rgbContainer.appendChild(rInput.container);
    rgbContainer.appendChild(gInput.container);
    rgbContainer.appendChild(bInput.container);
    
    // 画板上的选择器指示器
    const canvasIndicator = document.createElement("div");
    canvasIndicator.style.cssText = `
        position: absolute;
        width: 14px;
        height: 14px;
        border: 2px solid white;
        border-radius: 50%;
        pointer-events: none;
        box-shadow: 0 0 0 1px black, 0 2px 4px rgba(0,0,0,0.5);
        transform: translate(-50%, -50%);
    `;
    
    const canvasWrapper = document.createElement("div");
    canvasWrapper.style.position = "relative";
    canvasWrapper.appendChild(colorCanvas);
    canvasWrapper.appendChild(canvasIndicator);
    
    // 绘制颜色画板
    function drawColorCanvas() {
        // 绘制饱和度渐变
        const satGradient = ctx.createLinearGradient(0, 0, colorCanvas.width, 0);
        satGradient.addColorStop(0, "white");
        satGradient.addColorStop(1, `hsl(${currentH}, 100%, 50%)`);
        ctx.fillStyle = satGradient;
        ctx.fillRect(0, 0, colorCanvas.width, colorCanvas.height);
        
        // 绘制亮度渐变
        const valGradient = ctx.createLinearGradient(0, 0, 0, colorCanvas.height);
        valGradient.addColorStop(0, "rgba(0, 0, 0, 0)");
        valGradient.addColorStop(1, "black");
        ctx.fillStyle = valGradient;
        ctx.fillRect(0, 0, colorCanvas.width, colorCanvas.height);
    }
    
    // 更新所有显示
    function updateAll() {
        const rgb = hsvToRgb(currentH, currentS, currentV);
        const hex = rgbToHex(rgb.r, rgb.g, rgb.b);
        
        preview.style.background = hex;
        hexInput.value = hex.toUpperCase();
        rInput.input.value = rgb.r;
        gInput.input.value = rgb.g;
        bInput.input.value = rgb.b;
        
        // 更新指示器位置
        const x = (currentS / 100) * colorCanvas.width;
        const y = ((100 - currentV) / 100) * colorCanvas.height;
        canvasIndicator.style.left = x + "px";
        canvasIndicator.style.top = y + "px";
        
        const hueX = (currentH / 360) * hueCanvas.width;
        hueIndicator.style.left = hueX + "px";
        
        // 实时更新节点颜色
        if (node.color !== undefined) {
            node.color = hex;
        } else {
            node.bgcolor = hex;
        }
        app.canvas.setDirty(true);
    }
    
    drawColorCanvas();
    updateAll();
    
    // 画板交互
    let isDraggingCanvas = false;
    
    function handleCanvasInteraction(e) {
        const rect = colorCanvas.getBoundingClientRect();
        const x = Math.max(0, Math.min(e.clientX - rect.left, rect.width));
        const y = Math.max(0, Math.min(e.clientY - rect.top, rect.height));
        
        currentS = (x / rect.width) * 100;
        currentV = 100 - (y / rect.height) * 100;
        
        updateAll();
    }
    
    colorCanvas.addEventListener("mousedown", (e) => {
        isDraggingCanvas = true;
        handleCanvasInteraction(e);
    });
    
    document.addEventListener("mousemove", (e) => {
        if (isDraggingCanvas) {
            handleCanvasInteraction(e);
        }
    });
    
    document.addEventListener("mouseup", () => {
        isDraggingCanvas = false;
    });
    
    // 色相滑块交互
    let isDraggingHue = false;
    
    function handleHueInteraction(e) {
        const rect = hueSliderContainer.getBoundingClientRect();
        const x = Math.max(0, Math.min(e.clientX - rect.left, rect.width));
        currentH = (x / rect.width) * 360;
        
        drawColorCanvas();
        updateAll();
    }
    
    hueSliderContainer.addEventListener("mousedown", (e) => {
        isDraggingHue = true;
        handleHueInteraction(e);
    });
    
    document.addEventListener("mousemove", (e) => {
        if (isDraggingHue) {
            handleHueInteraction(e);
        }
    });
    
    document.addEventListener("mouseup", () => {
        isDraggingHue = false;
    });
    
    // HEX输入
    hexInput.addEventListener("input", (e) => {
        let hex = e.target.value;
        if (!hex.startsWith("#")) hex = "#" + hex;
        
        if (/^#[0-9A-Fa-f]{6}$/.test(hex)) {
            const rgb = hexToRgb(hex);
            const hsv = rgbToHsv(rgb.r, rgb.g, rgb.b);
            currentH = hsv.h;
            currentS = hsv.s;
            currentV = hsv.v;
            drawColorCanvas();
            updateAll();
        }
    });
    
    // RGB输入
    [rInput, gInput, bInput].forEach(input => {
        input.input.addEventListener("input", () => {
            const r = parseInt(rInput.input.value) || 0;
            const g = parseInt(gInput.input.value) || 0;
            const b = parseInt(bInput.input.value) || 0;
            
            const hsv = rgbToHsv(r, g, b);
            currentH = hsv.h;
            currentS = hsv.s;
            currentV = hsv.v;
            drawColorCanvas();
            updateAll();
        });
    });
    
    // 按钮容器
    const btnContainer = document.createElement("div");
    btnContainer.style.cssText = `
        display: flex;
        gap: 10px;
        justify-content: center;
        margin-top: 20px;
    `;
    
    // 确认按钮
    const confirmBtn = document.createElement("button");
    confirmBtn.textContent = "✅ 确认";
    confirmBtn.style.cssText = `
        flex: 1;
        background: rgba(100, 189, 200, 0.3);
        border: 2px solid rgba(100, 189, 200, 0.5);
        color: rgba(100, 189, 200, 1);
        padding: 12px 24px;
        border-radius: 8px;
        cursor: pointer;
        font-size: 15px;
        font-weight: bold;
        transition: all 0.3s ease;
    `;
    
    confirmBtn.onmouseenter = () => {
        confirmBtn.style.background = "rgba(100, 189, 200, 0.5)";
        confirmBtn.style.transform = "scale(1.05)";
    };
    
    confirmBtn.onmouseleave = () => {
        confirmBtn.style.background = "rgba(100, 189, 200, 0.3)";
        confirmBtn.style.transform = "scale(1)";
    };
    
    confirmBtn.onclick = () => {
        const rgb = hsvToRgb(currentH, currentS, currentV);
        const finalColor = rgbToHex(rgb.r, rgb.g, rgb.b);
        
        if (node.color !== undefined) {
            node.color = finalColor;
        } else {
            node.bgcolor = finalColor;
        }
        
        if (!node.properties) {
            node.properties = {};
        }
        node.properties.customColor = finalColor;
        
        app.canvas.setDirty(true);
        document.body.removeChild(overlay);
    };
    
    // 取消按钮
    const cancelBtn = document.createElement("button");
    cancelBtn.textContent = "❌ 取消";
    cancelBtn.style.cssText = `
        flex: 1;
        background: rgba(100, 100, 100, 0.3);
        border: 2px solid rgba(255, 255, 255, 0.2);
        color: rgba(255, 255, 255, 0.9);
        padding: 12px 24px;
        border-radius: 8px;
        cursor: pointer;
        font-size: 15px;
        font-weight: 500;
        transition: all 0.3s ease;
    `;
    
    cancelBtn.onmouseenter = () => {
        cancelBtn.style.background = "rgba(100, 100, 100, 0.5)";
    };
    
    cancelBtn.onmouseleave = () => {
        cancelBtn.style.background = "rgba(100, 100, 100, 0.3)";
    };
    
    cancelBtn.onclick = () => {
        if (node.color !== undefined) {
            node.color = currentColor;
        } else {
            node.bgcolor = currentColor;
        }
        app.canvas.setDirty(true);
        document.body.removeChild(overlay);
    };
    
    btnContainer.appendChild(confirmBtn);
    btnContainer.appendChild(cancelBtn);
    
    // 点击遮罩层关闭
    overlay.onclick = (e) => {
        if (e.target === overlay) {
            if (node.color !== undefined) {
                node.color = currentColor;
            } else {
                node.bgcolor = currentColor;
            }
            app.canvas.setDirty(true);
            document.body.removeChild(overlay);
        }
    };
    
    // 组装
    canvasContainer.appendChild(canvasWrapper);
    canvasContainer.appendChild(hueSliderContainer);
    
    rightPanel.appendChild(preview);
    rightPanel.appendChild(hexContainer);
    rightPanel.appendChild(rgbContainer);
    
    mainContainer.appendChild(canvasContainer);
    mainContainer.appendChild(rightPanel);
    
    modal.appendChild(title);
    modal.appendChild(nodeName);
    modal.appendChild(mainContainer);
    modal.appendChild(btnContainer);
    overlay.appendChild(modal);
    document.body.appendChild(overlay);
}

// 注册扩展
app.registerExtension({
    name: "dapao.nodeColorPicker",
    
    async setup() {
        const style = document.createElement("style");
        style.textContent = `
            @keyframes modalFadeIn {
                from {
                    opacity: 0;
                    transform: scale(0.9) translateY(-20px);
                }
                to {
                    opacity: 1;
                    transform: scale(1) translateY(0);
                }
            }
            
            input[type="number"]::-webkit-inner-spin-button,
            input[type="number"]::-webkit-outer-spin-button {
                opacity: 1;
            }
        `;
        document.head.appendChild(style);
    },
    
    async beforeRegisterNodeDef(nodeType, nodeData, app) {
        const originalGetExtraMenuOptions = nodeType.prototype.getExtraMenuOptions;
        
        nodeType.prototype.getExtraMenuOptions = function(canvas, options) {
            if (originalGetExtraMenuOptions) {
                originalGetExtraMenuOptions.apply(this, arguments);
            }
            
            options.unshift({
                content: "🎨 修改节点颜色",
                callback: () => {
                    const currentColor = this.color || this.bgcolor || "#353535";
                    createColorPicker(this, currentColor);
                }
            });
        };
        
        const originalOnConfigure = nodeType.prototype.onConfigure;
        nodeType.prototype.onConfigure = function(info) {
            if (originalOnConfigure) {
                originalOnConfigure.apply(this, arguments);
            }
            
            if (info.properties && info.properties.customColor) {
                if (this.color !== undefined) {
                    this.color = info.properties.customColor;
                } else {
                    this.bgcolor = info.properties.customColor;
                }
            }
        };
    }
});
