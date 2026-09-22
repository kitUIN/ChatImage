package io.github.kituin.chatimage.tool;

// IF >= fabric-26.1
//import net.minecraft.client.Minecraft;
//import net.minecraft.client.gui.screens.Screen;
//import net.minecraft.client.gui.components.Button;
//import net.minecraft.network.chat.CommonComponents;
//import net.minecraft.network.chat.Component;
//import net.minecraft.network.chat.MutableComponent;
// ELSE
//import net.minecraft.client.MinecraftClient;
//import net.minecraft.client.gui.screen.Screen;
//import net.minecraft.client.gui.widget.ButtonWidget;
//import net.minecraft.text.*;
// END IF

public class SimpleUtil {

    public static void setScreen(
// IF >= fabric-26.1
//            Minecraft client,
// ELSE
//            MinecraftClient client,
// END IF
            Screen screen) {
// IF fabric-1.16.5
//        client.openScreen(screen);
// ELSE IF >= fabric-26.1
//        client.gui.setScreen(screen);
// ELSE
//        client.setScreen(screen);
// END IF
    }
    public static
// IF >= fabric-26.1
//            MutableComponent
// ELSE
//            MutableText
// END IF
    createTranslatableComponent(String text){
// IF fabric-1.16.5 || fabric-1.18.2
//        return new TranslatableText(text);
// ELSE IF >= fabric-26.1
//        return Component.translatable(text);
// ELSE
//        return Text.translatable(text);
// END IF
    }
    public static
// IF >= fabric-26.1
//            MutableComponent
// ELSE
//            MutableText
// END IF
    createTranslatableComponent(String key, Object... args){
// IF fabric-1.16.5 || fabric-1.18.2
//        return new TranslatableText(key, args);
// ELSE IF >= fabric-26.1
//        return Component.translatable(key, args);
// ELSE
//        return Text.translatable(key, args);
// END IF
    }
    

    public static
// IF >= fabric-26.1
//            MutableComponent
// ELSE
//            MutableText
// END IF
    createLiteralComponent(String text){
// IF fabric-1.16.5 || fabric-1.18.2
//        return new LiteralText(text);
// ELSE IF >= fabric-26.1
//        return Component.literal(text);
// ELSE
//        return Text.literal(text);
// END IF
    }
    public static
// IF >= fabric-26.1
//            MutableComponent
// ELSE
//            MutableText
// END IF
    composeGenericOptionText(
// IF >= fabric-26.1
//            Component text, Component value
// ELSE
//            Text text, Text value
// END IF
    ) {
// IF fabric-1.16.5
//        return new TranslatableText("options.generic_value", text, value);
// ELSE IF fabric-1.18.2
//        return net.minecraft.client.gui.screen.ScreenTexts.composeGenericOptionText(text,value);
// ELSE IF >= fabric-26.1
//        return CommonComponents.optionNameValue(text,value);
// ELSE
//        return net.minecraft.screen.ScreenTexts.composeGenericOptionText(text,value);
// END IF
    }

}
