#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "LandmarkMarker.generated.h"

/** A named place. The actor's transform is a viewpoint at eye height; Focus is the centre of the area it names. */
UCLASS()
class HALQAVAR_API ALandmarkMarker : public AActor
{
	GENERATED_BODY()

public:
	ALandmarkMarker();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landmark")
	FString Title;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landmark")
	FString Blurb;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landmark")
	FVector Focus = FVector::ZeroVector;

	/** Horizontal distance from Focus within which the HUD announces this place. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landmark")
	float Radius = 6000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landmark")
	int32 Order = 0;

	/** The viewpoint hangs in the air, so travellers arrive flying. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Landmark")
	bool bAerial = false;

	static TArray<ALandmarkMarker*> GetSorted(const UWorld* World);
};
