package com.snapval.app

import android.app.Application
import com.snapval.app.data.SnapValDatabase

class SnapValApp : Application() {
    val database: SnapValDatabase by lazy {
        SnapValDatabase.getInstance(this)
    }
}
