package com.example.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import com.example.app.ui.screens.MainDriverScreen
import com.example.app.ui.theme.AppTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        
        android.webkit.WebView.setWebContentsDebuggingEnabled(true)
        
        enableEdgeToEdge()
        setContent {
            AppTheme {
                MainDriverScreen()
            }
        }
    }
}