#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "KitPieces.generated.h"

class UInstancedStaticMeshComponent;

/** Every copy of one kit mesh, drawn as a single instanced component. Filled by the Python level builder. */
UCLASS()
class HALQAVAR_API AKitPieces : public AActor
{
	GENERATED_BODY()

public:
	AKitPieces();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Kit")
	TObjectPtr<UInstancedStaticMeshComponent> Instances;
};
