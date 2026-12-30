// ONLY < fabric-26.1
// RENAME LimitPaddingScreen.java
package io.github.kituin.chatimage.gui;

import io.github.kituin.chatimage.widget.SettingSliderWidget;
import io.github.kituin.chatimage.settings.SliderSetting;

import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.widget.ButtonWidget;
// IF fabric-1.16.5
//import net.minecraft.client.gui.widget.ClickableWidget;
// ELSE
//import net.minecraft.client.gui.Drawable;
//import net.minecraft.client.gui.Element;
//import net.minecraft.client.gui.Selectable;
// END IF
// IF fabric-1.16.5
// ELSE IF >= fabric-1.19.3
//import net.minecraft.client.gui.tooltip.Tooltip;
//import net.minecraft.client.gui.widget.GridWidget;
//import net.minecraft.client.gui.widget.SimplePositioningWidget;
// END IF
// IF >= fabric-1.20
//import net.minecraft.client.gui.DrawContext;
// ELSE
//import net.minecraft.client.gui.widget.ClickableWidget;
//import #MatrixStack#;
// END IF
import #Component#;

import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;
import static io.github.kituin.chatimage.tool.SimpleUtil.setScreen;

@Environment(EnvType.CLIENT)
// IF < fabric-1.19.3
//public class LimitPaddingScreen extends ConfigRawScreen {
//    public LimitPaddingScreen(Screen screen) {
//        super(createTranslatableComponent("padding.chatimage.gui"), screen);
//    }
// ELSE
//public class LimitPaddingScreen extends Screen {
//    private final Screen parent;
//    public LimitPaddingScreen(Screen screen) {
//        super(createTranslatableComponent("padding.chatimage.gui"));
//        this.parent = screen;
//    }
// END IF

    protected void init() {
        super.init();
// IF < fabric-1.19.3
//        addDrawableWeight(new SettingSliderWidget(this.width / 2 - 154, this.height / 4 + 24 - 16, SliderSetting.LEFT, this.width, this.height,
//                getSliderTooltip(createTranslatableComponent(SliderSetting.LEFT.tooltip))));
//        addDrawableWeight(new SettingSliderWidget(this.width / 2 + 4, this.height / 4 + 24 - 16, SliderSetting.RIGHT, this.width, this.height,
//                getSliderTooltip(createTranslatableComponent(SliderSetting.RIGHT.tooltip))));
//        addDrawableWeight(new SettingSliderWidget(this.width / 2 - 154, this.height / 4 + 48 - 16, SliderSetting.TOP, this.width, this.height,
//                getSliderTooltip(createTranslatableComponent(SliderSetting.TOP.tooltip))));
//        addDrawableWeight(new SettingSliderWidget(this.width / 2 + 4, this.height / 4 + 48 - 16, SliderSetting.BOTTOM, this.width, this.height,
//                getSliderTooltip(createTranslatableComponent(SliderSetting.BOTTOM.tooltip))));
//        addDrawableWeight(new SettingSliderWidget(this.width / 2 - 154, this.height / 4 + 72 - 16, SliderSetting.WIDTH, this.width, this.height,
//                getSliderTooltip(createTranslatableComponent(SliderSetting.WIDTH.tooltip))));
//        addDrawableWeight(new SettingSliderWidget(this.width / 2 + 4, this.height / 4 + 72 - 16, SliderSetting.HEIGHT, this.width, this.height,
//                getSliderTooltip(createTranslatableComponent(SliderSetting.HEIGHT.tooltip))));
//        addDrawableWeight(new ButtonWidget(
//                this.width / 2 - 77, this.height / 4 + 96 + -16, 150, 20,
//                createTranslatableComponent("gui.back"), (button) -> {
//            if (this.client != null) {
//                setScreen(this.client, this.parent);
//            }
//        }));
// ELSE
//        GridWidget gridWidget = new GridWidget();
//        gridWidget.getMainPositioner().marginX(5).marginBottom(4).alignHorizontalCenter();
//        GridWidget.Adder adder = gridWidget.createAdder(2);
//        adder.add(new SettingSliderWidget(SliderSetting.LEFT, this.width, this.height));
//        adder.add(new SettingSliderWidget(SliderSetting.RIGHT, this.width, this.height));
//        adder.add(new SettingSliderWidget(SliderSetting.TOP, this.width, this.height));
//        adder.add(new SettingSliderWidget(SliderSetting.BOTTOM, this.width, this.height));
//        adder.add(new SettingSliderWidget(SliderSetting.WIDTH, this.width, this.height));
//        adder.add(new SettingSliderWidget(SliderSetting.HEIGHT, this.width, this.height));
//        adder.add(ButtonWidget.builder(createTranslatableComponent("gui.back"), (button) -> {
//            if (this.client != null) {
//                this.client.setScreen(this.parent);
//            }
//        }).build(), 2);
// IF fabric-1.19.3
//        gridWidget.recalculateDimensions();
//        SimplePositioningWidget.setPos(gridWidget, 0, this.height / 3 - 12, this.width, this.height, 0.5F, 0.0F);
//        addDrawableWeight(gridWidget);
// ELSE IF > fabric-1.19.3
//        gridWidget.refreshPositions();
//        SimplePositioningWidget.setPos(gridWidget, 0, this.height / 3 - 12, this.width, this.height, 0.5F, 0.0F);
//        gridWidget.forEachChild(this::addDrawableChild);
// END IF
//
// END IF


    }
//IF <= fabric-1.19.4
//    public void render(MatrixStack matrices, int mouseX, int mouseY, float delta) {
//        super.render(matrices, mouseX, mouseY, delta);
//        #drawCenteredTextWithShadow#(matrices, this.textRenderer, title, this.width / 2, this.height / 4 - 16, 16764108);
//    }
// ELSE
//    public void render(DrawContext matrices, int mouseX, int mouseY, float delta) {
//        super.render(matrices, mouseX, mouseY, delta);
//        matrices.#drawCenteredTextWithShadow#(this.textRenderer, title, this.width / 2, this.height / 4 - 16, 16764108);
//    }
// END IF

// IF fabric-1.16.5
//    public <T extends ClickableWidget> T addDrawableWeight(T element)
//    {
//        return this.addButton(element);
// ELSE
//    public <T extends Element & Drawable & Selectable> T addDrawableWeight(T element)
//    {
//        return this.addDrawableChild(element);
// END IF
    }
}
