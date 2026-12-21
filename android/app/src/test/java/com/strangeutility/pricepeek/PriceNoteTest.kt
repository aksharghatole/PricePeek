package com.strangeutility.pricepeek
import org.junit.Assert.*
import org.junit.Test
class PriceNoteTest {
    @Test fun amounts() {
        assertEquals(129950L,parsePaise("1299.50"))
        assertEquals(0L,parsePaise("0",true))
        assertNull(parsePaise("0"))
        assertNull(parsePaise("1.234"))
        assertNull(parsePaise("-1"))
        assertNull(parsePaise("NaN"))
        assertNull(parsePaise("1e4"))
    }
    @Test fun unknownDeliveryRoundTripsAndLegacyZeroRemainsKnown() {
        val unknown=PriceNote("unknown","item","store",10000,null,"","2026-11-26")
        val decoded=readNotes(encodeNotes(listOf(unknown)))
        assertEquals(listOf(unknown),decoded)
        assertNull(decoded.single().totalPaise)
        val legacy=readNotes("""[{"id":"legacy","product":"item","store":"store","item":10000,"delivery":0,"url":"","recorded":"2026-11-26"}]""")
        assertEquals(0L,legacy.single().deliveryPaise)
        assertEquals(10000L,legacy.single().totalPaise)
    }
    @Test fun total() {
        assertEquals(12500L,PriceNote("id","item","store",10000,2500,"","2026-11-26").totalPaise)
    }
}
