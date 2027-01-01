package com.snapval.app.data

import android.content.Context
import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.Room
import androidx.room.RoomDatabase
import kotlinx.coroutines.flow.Flow

@Entity(tableName = "scanned_items")
data class ScannedItemEntity(
    @PrimaryKey val id: String,
    val localPhotoUri: String?,
    val barcode: String?,
    val title: String,
    val searchQuery: String,
    val conditionName: String,
    val priceLowCents: Int,
    val priceMedianCents: Int,
    val priceHighCents: Int,
    val sourceTypeName: String,
    val confidenceName: String,
    val createdAtEpochMs: Long
)

@Dao
interface ScannedItemDao {
    @Query("SELECT * FROM scanned_items ORDER BY createdAtEpochMs DESC")
    fun observeAll(): Flow<List<ScannedItemEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insert(item: ScannedItemEntity)

    @Query("DELETE FROM scanned_items WHERE id = :id")
    suspend fun deleteById(id: String)
}

@Database(entities = [ScannedItemEntity::class], version = 1, exportSchema = false)
abstract class SnapValDatabase : RoomDatabase() {
    abstract fun scannedItemDao(): ScannedItemDao

    companion object {
        @Volatile
        private var INSTANCE: SnapValDatabase? = null

        fun getInstance(context: Context): SnapValDatabase {
            return INSTANCE ?: synchronized(this) {
                INSTANCE ?: Room.databaseBuilder(
                    context.applicationContext,
                    SnapValDatabase::class.java,
                    "snapval.db"
                ).build().also { INSTANCE = it }
            }
        }
    }
}
