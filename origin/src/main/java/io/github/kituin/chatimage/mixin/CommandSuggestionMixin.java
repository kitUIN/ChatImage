package io.github.kituin.chatimage.mixin;

import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.suggestion.Suggestions;
import io.github.kituin.ChatImageCode.ImageAccess;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import java.util.concurrent.CompletableFuture;

/** Remote suggestions would transmit the entire unfinished command before Enter. */
// IF >= *-26.4
//@Mixin(net.minecraft.client.multiplayer.ClientSuggestionContext.class)
// ELSE IF >= *-26.1
//@Mixin(net.minecraft.client.multiplayer.ClientSuggestionProvider.class)
// ELSE IF >= fabric-1.16.5
//@Mixin(net.minecraft.client.network.ClientCommandSource.class)
// ELSE
//@Mixin(net.minecraft.client.multiplayer.ClientSuggestionProvider.class)
// END IF
public abstract class CommandSuggestionMixin {
// IF forge-1.18.2
//    // Forge 39 passes a builder. Forge 40 removed it and changed the SRG name.
//    @org.spongepowered.asm.mixin.injection.Group(name = "chatimageSuggestions", min = 1, max = 1)
//    @Inject(method = "m_5497_(Lcom/mojang/brigadier/context/CommandContext;Lcom/mojang/brigadier/suggestion/SuggestionsBuilder;)Ljava/util/concurrent/CompletableFuture;",
//            at = @At("HEAD"), cancellable = true, remap = false, require = 0)
//    private void chatimage$legacyDraft(CommandContext<?> context,
//                                       com.mojang.brigadier.suggestion.SuggestionsBuilder builder,
//                                       CallbackInfoReturnable<CompletableFuture<Suggestions>> ci) {
//        chatimage$localDraft(context, ci);
//    }
//
//    @org.spongepowered.asm.mixin.injection.Group(name = "chatimageSuggestions", min = 1, max = 1)
//    @Inject(method = "customSuggestion", at = @At("HEAD"), cancellable = true, require = 0)
// ELSE IF >= fabric-1.16.5 && < fabric-26.1
//    @Inject(method = "getCompletions", at = @At("HEAD"), cancellable = true)
// ELSE
//    @Inject(method = "customSuggestion", at = @At("HEAD"), cancellable = true)
// END IF
    private void chatimage$localDraft(CommandContext<?> context,
// IF *-1.16.5
//                                      com.mojang.brigadier.suggestion.SuggestionsBuilder builder,
// END IF
                                      CallbackInfoReturnable<CompletableFuture<Suggestions>> ci) {
        if (ImageAccess.containsLocalUri(context.getInput())) ci.setReturnValue(Suggestions.empty());
    }
}
