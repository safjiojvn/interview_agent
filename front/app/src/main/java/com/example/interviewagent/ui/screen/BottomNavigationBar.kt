package com.example.interviewagent.ui.component

import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.sp
import com.example.interviewagent.R

sealed class BottomNavItem(
    val route: String,
    val label: String,
    val icon: String
) {
    object Home : BottomNavItem("home", "首页", "🏠")
    object Study : BottomNavItem("study", "学习",  "📚")
    object Profile : BottomNavItem("profile", "我的", "👤")
}

val bottomNavItems = listOf(
    BottomNavItem.Home,
    BottomNavItem.Study,
    BottomNavItem.Profile
)

@Composable
fun BottomNavigationBar(
    currentRoute: String,
    onNavigate: (String) -> Unit
) {
    NavigationBar {
        bottomNavItems.forEach { item ->
            NavigationBarItem(
                selected = currentRoute == item.route,
                onClick = { onNavigate(item.route) },
                icon = {
                    // 简化图标，使用文本或emoji
                    if (item.route == "home") {
                        Text("🏠", fontSize = 24.sp)
                    } else if (item.route == "study") {
                        Text("📚", fontSize = 24.sp)
                    } else {
                        Text("👤", fontSize = 24.sp)
                    }
                },
                label = { Text(item.label) }
            )
        }
    }
}