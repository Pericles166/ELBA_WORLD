namespace ElbaWorld.ControlCenter.Services.Contracts; public interface IWriteBoundaryPolicy { bool IsAllowed(string boundaryId,string relativeTarget); }
