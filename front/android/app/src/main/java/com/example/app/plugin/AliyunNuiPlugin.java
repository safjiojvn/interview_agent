package com.example.app.plugin;

import android.content.Context;
import android.util.Log;

import androidx.annotation.NonNull;
import androidx.annotation.Nullable;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

/**
 * AliyunNuiPlugin — 占位插件
 *
 * 阿里云实时转写（NUI WebSocket）已移除。
 * 当前 Android 录音识别统一走 @capgo/capacitor-audio-recorder +
 * 后端 FunASR 批量转写，与 iOS 逻辑一致。
 *
 * 如后续需要原生录音能力，可在本插件中扩展。
 */
@CapacitorPlugin(name = "AliyunNui")
public class AliyunNuiPlugin extends Plugin {

    private static final String TAG = "AliyunNui";

    // 阿里云实时转写相关代码已移除（录完再识别统一走前端 JS 层）

    @PluginMethod
    public void startRecognizing(PluginCall call) {
        Log.w(TAG, "startRecognizing: 阿里云实时转写已停用，请使用前端 JS 录音识别流程");
        call.resolve();
    }

    @PluginMethod
    public void stopRecognizing(PluginCall call) {
        Log.w(TAG, "stopRecognizing: 阿里云实时转写已停用");
        call.resolve();
    }

    @PluginMethod
    public void cancelRecognizing(PluginCall call) {
        Log.w(TAG, "cancelRecognizing: 阿里云实时转写已停用");
        call.resolve();
    }

    @Override
    protected void handleOnDestroy() {
        super.handleOnDestroy();
    }
}
