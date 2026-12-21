using System.Buffers.Binary;
using System.IO;
using System.Text.Json;

namespace ElbaWorld.ControlCenter.Services.Transport;

public static class FrameCodec
{
    public const int MaximumFrameBytes = 16 * 1024 * 1024;

    public static async Task WriteAsync(Stream output, object value, CancellationToken cancellationToken)
    {
        byte[] payload = JsonSerializer.SerializeToUtf8Bytes(value, ProtocolJson.Options);
        if (payload.Length is <= 0 or > MaximumFrameBytes) throw new ProtocolException("FRAME_TOO_LARGE");
        byte[] header = new byte[4];
        BinaryPrimitives.WriteUInt32BigEndian(header, (uint)payload.Length);
        await output.WriteAsync(header, cancellationToken);
        await output.WriteAsync(payload, cancellationToken);
        await output.FlushAsync(cancellationToken);
    }

    public static async Task<JsonDocument> ReadAsync(Stream input, CancellationToken cancellationToken)
    {
        byte[] header = new byte[4];
        await ReadExactlyAsync(input, header, cancellationToken);
        uint length = BinaryPrimitives.ReadUInt32BigEndian(header);
        if (length is 0 or > MaximumFrameBytes) throw new ProtocolException("FRAME_TOO_LARGE");
        byte[] payload = new byte[length];
        await ReadExactlyAsync(input, payload, cancellationToken);
        try { return JsonDocument.Parse(payload); }
        catch (JsonException exception) { throw new ProtocolException("MALFORMED_FRAME", exception); }
    }

    private static async Task ReadExactlyAsync(Stream input, Memory<byte> target, CancellationToken cancellationToken)
    {
        int offset = 0;
        while (offset < target.Length)
        {
            int read = await input.ReadAsync(target[offset..], cancellationToken);
            if (read == 0) throw new EndOfStreamException("Control plane closed the framed stream.");
            offset += read;
        }
    }
}

public sealed class ProtocolException(string reasonKey, Exception? inner = null) : Exception(reasonKey, inner)
{
    public string ReasonKey { get; } = reasonKey;
}

internal static class ProtocolJson
{
    internal static readonly JsonSerializerOptions Options = new(JsonSerializerDefaults.Web)
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        DictionaryKeyPolicy = JsonNamingPolicy.SnakeCaseLower,
        WriteIndented = false
    };
}
