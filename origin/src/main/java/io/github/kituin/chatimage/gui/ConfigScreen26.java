// ONLY >= fabric-26.1 || >= neoforge-26.1
// RENAME ConfigScreen.java
package io.github.kituin.chatimage.gui;

import io.github.kituin.chatimage.message.MinecraftMessages;
import io.github.kituin.chatimage.widget.SettingSliderWidget;
import io.github.kituin.chatimage.settings.SliderSetting;

// IF >= fabric-26.1
//import net.fabricmc.api.EnvType;
//import net.fabricmc.api.Environment;
// END IF
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.gui.layouts.FrameLayout;
import net.minecraft.client.gui.layouts.GridLayout;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;

import java.util.function.BooleanSupplier;
import java.util.function.Consumer;

import static io.github.kituin.chatimage.client.ChatImageClient.CONFIG;
import static io.github.kituin.chatimage.tool.SimpleUtil.*;

// IF >= fabric-26.1
//@Environment(EnvType.CLIENT)
// END IF
public class ConfigScreen extends SettingsScreen {
    private final Screen parent;

    public ConfigScreen(Screen screen) {
        super(createTranslatableComponent("config.chatimage.category"));
        parent = screen;
    }

    public ConfigScreen() {
        this(null);
    }
    @Override
    protected void init() {
        super.init();
        GridLayout gridWidget = new GridLayout();
        gridWidget.defaultCellSetting().paddingHorizontal(5).paddingBottom(4).alignHorizontallyCenter();
        GridLayout.RowHelper adder = gridWidget.createRowHelper(2);
        adder.addChild(toggle("nsfw", () -> !CONFIG.nsfw, enabled -> CONFIG.nsfw = !enabled));
        adder.addChild(new SettingSliderWidget(SliderSetting.GIF, this.width, this.height));
        adder.addChild(new SettingSliderWidget(SliderSetting.TIMEOUT, this.width, this.height));
        adder.addChild(Button.builder(Component.translatable("padding.chatimage.gui"), button -> {
            if (minecraft != null) setScreen(minecraft, new LimitPaddingScreen(this));
        }).tooltip(Tooltip.create(Component.translatable("padding.chatimage.tooltip"))).build());
        adder.addChild(parsingToggle("cq", () -> CONFIG.cqCode, value -> CONFIG.cqCode = value));
        adder.addChild(parsingToggle("uri", () -> CONFIG.checkImageUri, value -> CONFIG.checkImageUri = value));
        adder.addChild(toggle("drag", () -> CONFIG.dragUseCicode, value -> CONFIG.dragUseCicode = value));
        adder.addChild(toggle("image.drag", () -> CONFIG.dragImage, value -> CONFIG.dragImage = value));
        adder.addChild(parsingToggle("experimental.component", () -> CONFIG.experimentalTextComponentCompatibility,
                value -> CONFIG.experimentalTextComponentCompatibility = value));
        adder.addChild(toggle("filename", () -> CONFIG.autoUseFileName, value -> CONFIG.autoUseFileName = value));
        adder.addChild(new SettingSliderWidget(SliderSetting.FILE_SIZE, this.width, this.height));
        adder.addChild(Button.builder(Component.translatable("gui.back"), (button) -> {
            if (this.minecraft != null) {
                setScreen(this.minecraft, this.parent);
            }
        }).build());
        gridWidget.arrangeElements();
        FrameLayout.alignInRectangle(gridWidget, 0, this.height / 3 - 12, this.width, this.height, 0.5F, 0.0F);
        gridWidget.visitWidgets(this::addRenderableWidget);
    }

    private static Button parsingToggle(String option, BooleanSupplier read, Consumer<Boolean> write) {
        return toggle(option, read, value -> {
            write.accept(value);
            MinecraftMessages.refresh();
        });
    }

    private static Button toggle(String option, BooleanSupplier read, Consumer<Boolean> write) {
        String key = option + ".chatimage.gui";
        Button.Builder builder = Button.builder(getEnable(key, read.getAsBoolean()), button -> {
            write.accept(!read.getAsBoolean());
            button.setMessage(getEnable(key, read.getAsBoolean()));
            CONFIG.save();
        });
        if (!option.equals("uri")) builder.tooltip(Tooltip.create(Component.translatable(option + ".chatimage.tooltip")));
        return builder.build();
    }

    public static MutableComponent getEnable(String key, boolean enable) {
        return composeGenericOptionText(createTranslatableComponent(key),
                createTranslatableComponent((enable ? "open" : "close") + ".chatimage.common"));
    }
}
