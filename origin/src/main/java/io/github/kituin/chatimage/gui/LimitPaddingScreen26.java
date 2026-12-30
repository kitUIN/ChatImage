// ONLY >= fabric-26.1 || >= neoforge-26.1
// RENAME LimitPaddingScreen.java
package io.github.kituin.chatimage.gui;

import io.github.kituin.chatimage.widget.SettingSliderWidget;
import io.github.kituin.chatimage.settings.SliderSetting;

// IF >= fabric-26.1
//import net.fabricmc.api.EnvType;
//import net.fabricmc.api.Environment;
// END IF
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.layouts.FrameLayout;
import net.minecraft.client.gui.layouts.GridLayout;
import net.minecraft.client.gui.screens.Screen;

import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;
import static io.github.kituin.chatimage.tool.SimpleUtil.setScreen;

// IF >= fabric-26.1
//@Environment(EnvType.CLIENT)
// END IF
public class LimitPaddingScreen extends SettingsScreen {
    private final Screen parent;
    public LimitPaddingScreen(Screen screen) {
        super(createTranslatableComponent("padding.chatimage.gui"));
        this.parent = screen;
    }

    @Override
    protected void init() {
        super.init();
        GridLayout gridWidget = new GridLayout();
        gridWidget.defaultCellSetting().paddingHorizontal(5).paddingBottom(4).alignHorizontallyCenter();
        GridLayout.RowHelper adder = gridWidget.createRowHelper(2);
        adder.addChild(new SettingSliderWidget(SliderSetting.LEFT, this.width, this.height));
        adder.addChild(new SettingSliderWidget(SliderSetting.RIGHT, this.width, this.height));
        adder.addChild(new SettingSliderWidget(SliderSetting.TOP, this.width, this.height));
        adder.addChild(new SettingSliderWidget(SliderSetting.BOTTOM, this.width, this.height));
        adder.addChild(new SettingSliderWidget(SliderSetting.WIDTH, this.width, this.height));
        adder.addChild(new SettingSliderWidget(SliderSetting.HEIGHT, this.width, this.height));
        adder.addChild(Button.builder(createTranslatableComponent("gui.back"), (button) -> {
            if (this.minecraft != null) {
                setScreen(this.minecraft, this.parent);
            }
        }).build(), 2);
        gridWidget.arrangeElements();
        FrameLayout.alignInRectangle(gridWidget, 0, this.height / 3 - 12, this.width, this.height, 0.5F, 0.0F);
        gridWidget.visitWidgets(this::addRenderableWidget);

    }
}
