using ElbaWorld.ControlCenter.Models.Generated;
namespace ElbaWorld.ControlCenter.Services.Contracts; public interface IAuditReceiptService { Task<ControlResponseEnvelope> GetReceiptAsync(QueryRequest request,CancellationToken cancellationToken); }
