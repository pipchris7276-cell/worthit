package com.snapval.app.data

import com.snapval.app.BuildConfig
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.RequestBody
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.GET
import retrofit2.http.Multipart
import retrofit2.http.POST
import retrofit2.http.Part
import retrofit2.http.Query
import java.util.concurrent.TimeUnit

interface SnapValApi {
    @Multipart
    @POST("v1/estimate")
    suspend fun estimateItem(
        @Part image: MultipartBody.Part,
        @Part("barcode") barcode: RequestBody? = null,
        @Part("condition") condition: RequestBody? = null,
        @Part("hint") hint: RequestBody? = null,
        @Part("marketplaces") marketplaces: RequestBody? = null
    ): ValuationResponse

    @GET("v1/comps")
    suspend fun requeryComps(
        @Query("query") query: String,
        @Query("condition") condition: String,
        @Query("marketplaces") marketplaces: String? = null
    ): ValuationResponse
}

object ApiClient {
    private val okHttpClient: OkHttpClient by lazy {
        OkHttpClient.Builder()
            .connectTimeout(15, TimeUnit.SECONDS)
            .readTimeout(45, TimeUnit.SECONDS)
            .build()
    }

    val api: SnapValApi by lazy {
        Retrofit.Builder()
            .baseUrl(BuildConfig.API_BASE_URL)
            .client(okHttpClient)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(SnapValApi::class.java)
    }
}
