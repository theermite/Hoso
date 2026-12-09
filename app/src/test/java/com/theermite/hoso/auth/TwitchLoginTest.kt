package com.theermite.hoso.auth

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class TwitchLoginTest {

    @Test
    fun parseDeviceCode_readsAllFields() {
        val body = """{"device_code":"dev123","expires_in":1800,"interval":5,
            "user_code":"ABCDEFGH","verification_uri":"https://www.twitch.tv/activate?device-code=ABCDEFGH"}"""
        val d = TwitchLogin.parseDeviceCode(body)!!
        assertEquals("dev123", d.deviceCode)
        assertEquals("ABCDEFGH", d.userCode)
        assertEquals(1800, d.expiresInSec)
        assertEquals(5, d.intervalSec)
        assertTrue(d.verificationUri.startsWith("https://www.twitch.tv/activate"))
    }

    @Test
    fun parseDeviceCode_missingFields_isNull() {
        assertNull(TwitchLogin.parseDeviceCode("""{"user_code":"X"}"""))
        assertNull(TwitchLogin.parseDeviceCode("pas du json"))
    }

    @Test
    fun parseDeviceCode_defaultsIntervalWhenAbsent() {
        val body = """{"device_code":"d","expires_in":600,"user_code":"U","verification_uri":"https://x"}"""
        assertEquals(TwitchLogin.DEFAULT_INTERVAL_SEC, TwitchLogin.parseDeviceCode(body)!!.intervalSec)
    }

    @Test
    fun parseToken_success() {
        val r = TwitchLogin.parseTokenResponse(200, """{"access_token":"tok","refresh_token":"r","expires_in":14000}""")
        assertEquals(TwitchLogin.Poll.Token("tok"), r)
    }

    @Test
    fun parseToken_pending() {
        val r = TwitchLogin.parseTokenResponse(400, """{"status":400,"message":"authorization_pending"}""")
        assertEquals(TwitchLogin.Poll.Pending, r)
    }

    @Test
    fun parseToken_slowDown() {
        val r = TwitchLogin.parseTokenResponse(400, """{"status":400,"message":"slow_down"}""")
        assertEquals(TwitchLogin.Poll.SlowDown, r)
    }

    @Test
    fun parseToken_deniedAndExpired() {
        assertEquals(
            TwitchLogin.Poll.Denied,
            TwitchLogin.parseTokenResponse(400, """{"status":400,"message":"access_denied"}"""),
        )
        assertEquals(
            TwitchLogin.Poll.Expired,
            TwitchLogin.parseTokenResponse(400, """{"status":400,"message":"invalid device code"}"""),
        )
    }

    @Test
    fun parseToken_unknownError_isFailed_andGarbageIsFailed() {
        assertTrue(TwitchLogin.parseTokenResponse(500, "oups") is TwitchLogin.Poll.Failed)
        assertTrue(TwitchLogin.parseTokenResponse(400, """{"message":"autre"}""") is TwitchLogin.Poll.Failed)
        assertTrue(TwitchLogin.parseTokenResponse(200, "{}") is TwitchLogin.Poll.Failed)
    }

    @Test
    fun parseUser_readsIdAndLogin() {
        val u = TwitchLogin.parseUser("""{"data":[{"id":"42","login":"theermite","display_name":"TheErmite"}]}""")!!
        assertEquals("42", u.id)
        assertEquals("theermite", u.login)
        assertNull(TwitchLogin.parseUser("""{"data":[]}"""))
    }

    @Test
    fun parseStreamKey_readsKey_andNullWhenAbsent() {
        assertEquals("live_1_abc", TwitchLogin.parseStreamKey("""{"data":[{"stream_key":"live_1_abc"}]}"""))
        assertNull(TwitchLogin.parseStreamKey("""{"data":[]}"""))
        assertNull(TwitchLogin.parseStreamKey("n'importe quoi"))
    }

    @Test
    fun scope_isOnlyTheStreamKey() {
        assertEquals("channel:read:stream_key", TwitchLogin.SCOPE)
    }
}
