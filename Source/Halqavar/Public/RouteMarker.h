#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RouteMarker.generated.h"

/** The walk from the gate to the floor of the well. The verification run follows it to prove the city can be crossed on foot. */
UCLASS()
class HALQAVAR_API ARouteMarker : public AActor
{
	GENERATED_BODY()

public:
	/** World positions at ground level, in walking order. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Route")
	TArray<FVector> Points;
};
