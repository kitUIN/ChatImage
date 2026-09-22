package io.github.kituin.chatimage.gui;

import it.unimi.dsi.fastutil.booleans.BooleanConsumer;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;

// IF >= fabric-26.1
//import net.minecraft.client.gui.GuiGraphicsExtractor;
//import net.minecraft.client.gui.screens.ConfirmScreen;
//import net.minecraft.network.chat.Component;
// ELSE
//import net.minecraft.client.gui.screen.ConfirmScreen;
// IF fabric-1.16.5
//import net.minecraft.client.gui.widget.ClickableWidget;
// ELSE
//import net.minecraft.client.gui.Drawable;
//import net.minecraft.client.gui.Element;
//import net.minecraft.client.gui.Selectable;
// END IF
// IF >= fabric-1.20
//import net.minecraft.client.gui.DrawContext;
// ELSE
//import net.minecraft.client.util.math.MatrixStack;
// END IF
// IF fabric-1.16.5 || fabric-1.18.2
//import net.minecraft.client.gui.screen.ScreenTexts;
// ELSE
//import net.minecraft.screen.ScreenTexts;
// END IF
//
//import net.minecraft.client.gui.widget.ButtonWidget;
//import net.minecraft.text.Text;
// END IF

import static io.github.kituin.chatimage.tool.SimpleUtil.*;

@Environment(EnvType.CLIENT)
public class ConfirmNsfwScreen extends ConfirmScreen {

    public ConfirmNsfwScreen(BooleanConsumer callback, String link) {
        this(callback, createTranslatableComponent("nsfw.chatimage.open"), createLiteralComponent(link));
    }

// IF >= fabric-26.1
//    public ConfirmNsfwScreen(BooleanConsumer callback, Component title, Component message) {
//        super(callback, title, message);
//    }
// ELSE
//    public ConfirmNsfwScreen(BooleanConsumer callback, Text title, Text message) {
//        super(callback, title, message);
// IF fabric-1.16.5 || fabric-1.18.2
//        this.yesTranslated = ScreenTexts.YES;
//        this.noTranslated = ScreenTexts.NO;
// ELSE
//        this.yesText = ScreenTexts.YES;
//        this.noText = ScreenTexts.NO;
// END IF
//    }
// END IF

// IF >= fabric-26.1
//    // 26.1+ 中原版 ConfirmScreen 已用 #addButtons(LinearLayout)# 作为唯一按钮注入点,
//    // 其默认实现即按 yesButtonComponent / noButtonComponent 生成 YES / NO 按钮,
//    // 因此这里不再重写 addButtons, 直接沿用原版布局.
// ELSE IF fabric-1.16.5 || fabric-1.18.2
//    protected void addButtons(int y) {
//        Text yesT = this.yesTranslated;
//        Text noT = this.noTranslated;
//        addDrawableWeight(new ButtonWidget(this.width / 2 - 50 - 52, y, 100, 20, yesT, (button) -> {
//            this.callback.accept(true);
//        }));
//        addDrawableWeight(new ButtonWidget(this.width / 2 - 50 + 52, y, 100, 20, noT, (button) -> {
//            this.callback.accept(false);
//        }));
//    }
// ELSE IF fabric-1.19.1 || fabric-1.19.2
//    protected void addButtons(int y) {
//        Text yesT = this.yesText;
//        Text noT = this.noText;
//        addDrawableWeight(new ButtonWidget(this.width / 2 - 50 - 52, y, 100, 20, yesT, (button) -> {
//            this.callback.accept(true);
//        }));
//        addDrawableWeight(new ButtonWidget(this.width / 2 - 50 + 52, y, 100, 20, noT, (button) -> {
//            this.callback.accept(false);
//        }));
//    }
// ELSE
//    protected void addButtons(int y) {
//        Text yesT = this.yesText;
//        Text noT = this.noText;
//        addDrawableWeight(new ButtonWidget.Builder(yesT, (button) -> {
//            this.callback.accept(true);
//        }).dimensions(this.width / 2 - 50 - 52, y, 100, 20).build());
//        addDrawableWeight(new ButtonWidget.Builder(noT, (button) -> {
//            this.callback.accept(false);
//        }).dimensions(this.width / 2 - 50 + 52, y, 100, 20).build());
//    }
// END IF

// IF >= fabric-26.1
//    public void extractRenderState(GuiGraphicsExtractor extractor, int mouseX, int mouseY, float delta) {
//        super.extractRenderState(extractor, mouseX, mouseY, delta);
//        extractor.centeredText(this.font, createTranslatableComponent("nsfw.chatimage.warning"), this.width / 2, 110, 16764108);
//    }
// ELSE IF > fabric-1.19.4
//    public void render(DrawContext matrices, int mouseX, int mouseY, float delta) {
//        super.render(matrices, mouseX, mouseY, delta);
//        matrices.#drawCenteredTextWithShadow#(this.textRenderer, createTranslatableComponent("nsfw.chatimage.warning"), this.width / 2, 110, 16764108);
//    }
// ELSE
//    public void render(MatrixStack matrices, int mouseX, int mouseY, float delta) {
//        super.render(matrices, mouseX, mouseY, delta);
//        #drawCenteredTextWithShadow#(matrices, this.textRenderer, createTranslatableComponent("nsfw.chatimage.warning"), this.width / 2, 110, 16764108);
//    }
// END IF
// IF >= fabric-26.1
//    // 26.1+ 不再需要 addDrawableWeight, 按钮已由原版 ConfirmScreen 自行注册
// ELSE IF fabric-1.16.5
//    public <T extends ClickableWidget> T addDrawableWeight(T element)
//    {
//        return this.addButton(element);
//    }
// ELSE
//    public <T extends Element & Drawable & Selectable> T addDrawableWeight(T element)
//    {
//        return this.addDrawableChild(element);
//    }
// END IF
}
