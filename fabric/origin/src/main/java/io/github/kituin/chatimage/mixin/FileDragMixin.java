package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.client.ChatImageClient;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
// IF >= fabric-26.1
//import net.minecraft.client.Minecraft;
//import net.minecraft.client.gui.screens.ChatScreen;
// ELSE
//import net.minecraft.client.MinecraftClient;
//import net.minecraft.client.Mouse;
//import #ChatScreen#;
// END IF
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.nio.file.Path;
import java.util.List;

@Environment(EnvType.CLIENT)
// IF >= fabric-26.1
//@Mixin(net.minecraft.client.gui.screens.Screen.class)
// ELSE
//@Mixin(Mouse.class)
// END IF
public class FileDragMixin {

// IF < fabric-26.1
//    @Shadow
//    @Final
//    private MinecraftClient client;
// END IF

// IF >= fabric-26.1
//    @Inject(at = @At("HEAD"), method = "onFilesDrop")
//    private void onFilesDrop(List<Path> paths, CallbackInfo ci) {
//        Minecraft client = Minecraft.getInstance();
//        if (client.gui.screen() instanceof ChatScreen &&
//                client.level != null && ChatImageClient.CONFIG.dragImage) {
//            StringBuilder sb = new StringBuilder();
//            for (Path o : paths) {
//                if (ChatImageClient.CONFIG.dragUseCicode) {
//                    sb.append("[[CICode,url=file:///").append(o).append("]]");
//                } else {
//                    sb.append("file:///").append(o);
//                }
//            }
//            client.gui.setScreen(new ChatScreen(sb.toString(), true));
//        }
//    }
// ELSE IF >= fabric-1.21.9
//    @Inject(at = @At("RETURN"), method = "onFilesDropped")
//    private void onFilesDropped(long window, List<Path> paths, int invalidFilesCount, CallbackInfo ci) {
//        if (this.#kituin$clientCurrentScreen# != null &&
//                this.#kituin$clientCurrentScreen# instanceof ChatScreen &&
//                this.client.world != null && ChatImageClient.CONFIG.dragImage) {
//            StringBuilder sb = new StringBuilder();
//            for (Path o : paths) {
//                if (ChatImageClient.CONFIG.dragUseCicode) {
//                    sb.append("[[CICode,url=file:///").append(o).append("]]");
//                } else {
//                    sb.append("file:///").append(o);
//                }
//            }
//            this.client.setScreen(new ChatScreen(sb.toString(), true));
//        }
//    }
// ELSE IF >= fabric-1.21
//    @Inject(at = @At("RETURN"), method = "onFilesDropped")
//    private void onFilesDropped(long window, List<Path> paths, int invalidFilesCount, CallbackInfo ci) {
//        if (this.#kituin$clientCurrentScreen# != null &&
//                this.#kituin$clientCurrentScreen# instanceof ChatScreen &&
//                this.client.world != null && ChatImageClient.CONFIG.dragImage) {
//            StringBuilder sb = new StringBuilder();
//            for (Path o : paths) {
//                if (ChatImageClient.CONFIG.dragUseCicode) {
//                    sb.append("[[CICode,url=file:///").append(o).append("]]");
//                } else {
//                    sb.append("file:///").append(o);
//                }
//            }
//            this.client.setScreen(new ChatScreen(sb.toString()));
//        }
//    }
// ELSE IF >= fabric-1.18.2
//    @Inject(at = @At("RETURN"), method = "onFilesDropped")
//    private void onFilesDropped(long window, List<Path> paths, CallbackInfo ci) {
//        if (this.#kituin$clientCurrentScreen# != null &&
//                this.#kituin$clientCurrentScreen# instanceof ChatScreen &&
//                this.client.world != null && ChatImageClient.CONFIG.dragImage) {
//            StringBuilder sb = new StringBuilder();
//            for (Path o : paths) {
//                if (ChatImageClient.CONFIG.dragUseCicode) {
//                    sb.append("[[CICode,url=file:///").append(o).append("]]");
//                } else {
//                    sb.append("file:///").append(o);
//                }
//            }
//            this.client.setScreen(new ChatScreen(sb.toString()));
//        }
//    }
// ELSE IF fabric-1.16.5
//    @Inject(at = @At("RETURN"), method = "method_29616")
//    private void onFilesDropped(long window, List<Path> paths, CallbackInfo ci) {
//        if (this.#kituin$clientCurrentScreen# != null &&
//                this.#kituin$clientCurrentScreen# instanceof ChatScreen &&
//                this.client.world != null && ChatImageClient.CONFIG.dragImage) {
//            StringBuilder sb = new StringBuilder();
//            for (Path o : paths) {
//                if (ChatImageClient.CONFIG.dragUseCicode) {
//                    sb.append("[[CICode,url=file:///").append(o).append("]]");
//                } else {
//                    sb.append("file:///").append(o);
//                }
//            }
//            this.client.openScreen(new ChatScreen(sb.toString()));
//        }
//    }
// END IF
}
